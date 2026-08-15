from datetime import date
from pathlib import Path

import pandas as pd

from fundamentals import is_missing
from scoring import add_peer_sector, build_sector_stats, score_row
from sectors import THRESHOLD_SECTORS, canonical_sector
from universe import row_universe_rejection_reason

SECTOR_THRESHOLDS = {
    "Technology": {
        "P/E_MAX": 30,
        "ROE_MIN": 15,
        "D/E_MAX": 1.5,
        "REV_GROWTH_MIN": 15,
    },
    "Healthcare": {
        "P/E_MAX": 25,
        "ROE_MIN": 10,
        "D/E_MAX": 2.0,
        "REV_GROWTH_MIN": 10,
    },
    "Utilities": {
        "P/E_MAX": 20,
        "ROE_MIN": 5,
        "D/E_MAX": 2.0,
        "REV_GROWTH_MIN": 5,
    },
    "Default": {
        "P/E_MAX": 20,
        "ROE_MIN": 10,
        "D/E_MAX": 1.0,
        "REV_GROWTH_MIN": 10,
    },
}

# RSI is a chase filter, not a value score. Overbought names are dropped.
# Oversold is a warning, not a reason to buy.
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70

WATCHLIST_SIZE = 25

SCREEN_JOBS = (
    ("processed_nasdaq_stock_data.csv", "filtered_stocks_nasdaq.txt"),
    ("processed_stock_data.csv", "filtered_stocks_sp500.txt"),
)


def get_sector_thresholds(sector):
    """
    Retrieve legacy absolute thresholds after mapping GICS aliases.
    Ranking uses sector-relative scores, not these cuts.
    """
    mapped = THRESHOLD_SECTORS.get(canonical_sector(sector), "Default")
    return SECTOR_THRESHOLDS.get(mapped, SECTOR_THRESHOLDS["Default"])


def _fail_if_missing_or(value, missing_label, predicate, fail_label):
    if is_missing(value):
        return f"{missing_label} (missing / unknown)"
    if predicate(value):
        return fail_label
    return None


def rsi_signal(rsi):
    """Return overbought, oversold, ok, or unknown."""
    if is_missing(rsi):
        return "unknown"
    if rsi >= RSI_OVERBOUGHT:
        return "overbought"
    if rsi < RSI_OVERSOLD:
        return "oversold"
    return "ok"


def evaluate_row(row, thresholds=None):
    """
    Return missed fundamental-criteria strings for one stock.

    Missing values fail that check. A blank Yahoo field is not a pass.
    RSI is handled separately: overbought is a hard veto, oversold is a flag.
    """
    sector = row.get("Sector", "Default")
    if thresholds is None:
        thresholds = get_sector_thresholds(sector)

    failed = []

    pe_fail = _fail_if_missing_or(
        row.get("P/E Ratio"),
        "P/E Ratio",
        lambda value: value > thresholds["P/E_MAX"],
        f"P/E Ratio (Value: {row.get('P/E Ratio')}, Threshold: {thresholds['P/E_MAX']})",
    )
    if pe_fail:
        failed.append(pe_fail)

    roe_fail = _fail_if_missing_or(
        row.get("ROE (%)"),
        "ROE",
        lambda value: value < thresholds["ROE_MIN"],
        f"ROE (Value: {row.get('ROE (%)')}, Threshold: {thresholds['ROE_MIN']}%)",
    )
    if roe_fail:
        failed.append(roe_fail)

    de_fail = _fail_if_missing_or(
        row.get("Debt-to-Equity Ratio"),
        "Debt-to-Equity",
        lambda value: value > thresholds["D/E_MAX"],
        f"Debt-to-Equity (Value: {row.get('Debt-to-Equity Ratio')}, Threshold: {thresholds['D/E_MAX']})",
    )
    if de_fail:
        failed.append(de_fail)

    growth_fail = _fail_if_missing_or(
        row.get("Revenue Growth (%)"),
        "Revenue Growth",
        lambda value: value < thresholds["REV_GROWTH_MIN"],
        f"Revenue Growth (Value: {row.get('Revenue Growth (%)')}, Threshold: {thresholds['REV_GROWTH_MIN']}%)",
    )
    if growth_fail:
        failed.append(growth_fail)

    return failed


def _format_score(value):
    if value is None:
        return "n/a"
    return f"{value:.0f}"


def _format_number(value, suffix=""):
    if value is None:
        return "n/a"
    return f"{value:.1f}{suffix}"


def _write_watchlist(file, results):
    for result in results:
        file.write(
            f"#{result['Rank']}: {result['Ticker']} ({result['Price']})  "
            f"score {_format_score(result['composite'])}\n"
        )
        file.write(f"  Sector: {result['peer_sector']}\n")
        file.write(
            f"  Value: {result['value_label']}  score {_format_score(result['value_score'])}  "
            f"P/E {_format_number(result['pe'])} vs sector median "
            f"{_format_number(result['pe_median'])}\n"
        )
        file.write(
            f"  Quality: {result['quality_label']}  score {_format_score(result['quality_score'])}  "
            f"ROE {_format_number(result['roe'], '%')} vs sector median "
            f"{_format_number(result['roe_median'], '%')}\n"
        )
        file.write(
            f"  Growth: {result['growth_label']}  score {_format_score(result['growth_score'])}  "
            f"Rev growth {_format_number(result['growth'], '%')} vs sector median "
            f"{_format_number(result['growth_median'], '%')}\n"
        )
        if result["weak_value_metric"]:
            file.write(
                f"  Debt/Equity: {_format_number(result['de'])} "
                f"(shown only; not a bank/REIT score)\n"
            )
            file.write(
                "  Note: trailing P/E is a weak value metric for this sector "
                "(banks / REITs).\n"
            )
        else:
            file.write(
                f"  Debt/Equity: {result['leverage_label']}  "
                f"{_format_number(result['de'])} vs sector median "
                f"{_format_number(result['de_median'])}\n"
            )
        rsi_value = result["RSI"]
        if result["RSI Signal"] == "oversold":
            file.write(f"  RSI: {rsi_value} (oversold — flag, not a buy signal)\n")
        elif result["RSI Signal"] == "unknown":
            file.write("  RSI: missing / unknown\n")
        else:
            file.write(f"  RSI: {rsi_value}\n")
        file.write("\n")


def analyze_processed_data(
    input_file="processed_nasdaq_stock_data.csv",
    output_file="filtered_stocks_nasdaq.txt",
    watchlist_size=WATCHLIST_SIZE,
):
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"No input file {input_file}; skipping.")
        return None

    raw = pd.read_csv(input_path)
    df = add_peer_sector(raw)
    stats = build_sector_stats(df)

    ranked = []
    skipped_universe = 0
    skipped_overbought = 0
    skipped_no_value = 0

    for _, row in df.iterrows():
        universe_reason = row_universe_rejection_reason(row)
        if universe_reason:
            skipped_universe += 1
            continue

        signal = rsi_signal(row.get("RSI"))
        if signal == "overbought":
            skipped_overbought += 1
            continue

        scored = score_row(row, stats)
        if scored is None or None in (
            scored["value_score"],
            scored["quality_score"],
            scored["growth_score"],
        ):
            skipped_no_value += 1
            continue

        ranked.append(
            {
                "Ticker": row["Ticker"],
                "Price": row["Price"],
                "RSI": row.get("RSI"),
                "RSI Signal": signal,
                **scored,
            }
        )

    ranked.sort(
        key=lambda item: (item["composite"] or -1, item["value_score"] or -1),
        reverse=True,
    )
    for index, item in enumerate(ranked, start=1):
        item["Rank"] = index

    watchlist = ranked[:watchlist_size]

    with open(output_file, "w") as file:
        file.write(f"Screen date: {date.today().isoformat()}\n")
        file.write(f"Source: {input_file}\n")
        file.write(f"Rows in file: {len(raw)}\n")
        file.write(f"Skipped (universe): {skipped_universe}\n")
        file.write(
            f"Skipped (RSI overbought >= {RSI_OVERBOUGHT}): {skipped_overbought}\n"
        )
        file.write(f"Skipped (incomplete value/quality/growth): {skipped_no_value}\n")
        file.write(f"Ranked names: {len(ranked)}\n")
        file.write(f"Watchlist (top {watchlist_size}): {len(watchlist)}\n")
        file.write(
            f"Watchlist with oversold flag (RSI < {RSI_OVERSOLD}): "
            f"{sum(1 for item in watchlist if item['RSI Signal'] == 'oversold')}\n"
        )
        file.write(
            "Value / quality / growth are scored vs this file's sector peers "
            "(0-100, higher is better).\n"
        )
        file.write(
            f"RSI >= {RSI_OVERBOUGHT} is a hard drop. RSI < {RSI_OVERSOLD} is a warning, "
            "not a buy signal.\n\n"
        )
        file.write("Sector P/E bars this run (cheap <= 25th pct, fair <= median):\n")
        for sector, sector_stats in stats.items():
            pe_stats = sector_stats["pe"]
            if pe_stats is None:
                continue
            file.write(
                f"  {sector}: 25th {pe_stats['p25']:.1f}  median {pe_stats['median']:.1f}  "
                f"n={pe_stats['count']}\n"
            )
        file.write("\n")
        _write_watchlist(file, watchlist)

    print(
        f"Filtered results saved to {output_file} "
        f"(top {len(watchlist)} of {len(ranked)} ranked, "
        f"{skipped_overbought} overbought skips)."
    )
    return watchlist


if __name__ == "__main__":
    ran_any = False
    for source, dest in SCREEN_JOBS:
        if Path(source).exists():
            analyze_processed_data(source, dest)
            ran_any = True
    if not ran_any:
        print(
            "No processed CSV found. Run excel_stocks_sp500.py or excel_stocks_nasdaq.py first."
        )
