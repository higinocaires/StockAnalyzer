from datetime import date
from pathlib import Path

import pandas as pd

from fundamentals import is_missing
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

MAX_FAILED_CRITERIA = 2

SCREEN_JOBS = (
    ("processed_nasdaq_stock_data.csv", "filtered_stocks_nasdaq.txt"),
    ("processed_stock_data.csv", "filtered_stocks_sp500.txt"),
)


def get_sector_thresholds(sector):
    """
    Retrieve thresholds for the given sector, or return default thresholds if sector is not found.
    """
    return SECTOR_THRESHOLDS.get(sector, SECTOR_THRESHOLDS["Default"])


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


def analyze_processed_data(
    input_file="processed_nasdaq_stock_data.csv",
    output_file="filtered_stocks_nasdaq.txt",
):
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"No input file {input_file}; skipping.")
        return None

    df = pd.read_csv(input_path)
    filtered_results = []
    skipped_universe = 0
    skipped_overbought = 0
    missing_metric_count = 0
    oversold_count = 0

    for _, row in df.iterrows():
        universe_reason = row_universe_rejection_reason(row)
        if universe_reason:
            skipped_universe += 1
            continue

        signal = rsi_signal(row.get("RSI"))
        if signal == "overbought":
            skipped_overbought += 1
            continue

        sector = row.get("Sector", "Default")
        failed_criteria = evaluate_row(row)
        has_missing = any("missing / unknown" in item for item in failed_criteria)

        if len(failed_criteria) <= MAX_FAILED_CRITERIA:
            if has_missing:
                missing_metric_count += 1
            if signal == "oversold":
                oversold_count += 1
            filtered_results.append(
                {
                    "Ticker": row["Ticker"],
                    "Price": row["Price"],
                    "Sector": sector,
                    "RSI": row.get("RSI"),
                    "RSI Signal": signal,
                    "Failed Criteria": failed_criteria,
                }
            )

    with open(output_file, "w") as file:
        file.write(f"Screen date: {date.today().isoformat()}\n")
        file.write(f"Source: {input_file}\n")
        file.write(f"Rows in file: {len(df)}\n")
        file.write(f"Skipped (universe): {skipped_universe}\n")
        file.write(
            f"Skipped (RSI overbought >= {RSI_OVERBOUGHT}): {skipped_overbought}\n"
        )
        file.write(
            f"Included (failed <= {MAX_FAILED_CRITERIA}): {len(filtered_results)}\n"
        )
        file.write(f"Included with missing metrics: {missing_metric_count}\n")
        file.write(
            f"Included with oversold flag (RSI < {RSI_OVERSOLD}): {oversold_count}\n"
        )
        file.write(
            "Note: missing Yahoo fields fail that check; they are not treated as a pass.\n"
        )
        file.write(
            f"Note: RSI >= {RSI_OVERBOUGHT} is a hard drop. RSI < {RSI_OVERSOLD} is a warning, not a buy signal.\n\n"
        )
        for result in filtered_results:
            file.write(f"Ticker: {result['Ticker']} ({result['Price']})\n")
            file.write(f"  Sector: {result['Sector']}\n")
            rsi_value = result["RSI"]
            if result["RSI Signal"] == "oversold":
                file.write(
                    f"  RSI: {rsi_value} (oversold — flag, not a buy signal)\n"
                )
            elif result["RSI Signal"] == "unknown":
                file.write("  RSI: missing / unknown\n")
            else:
                file.write(f"  RSI: {rsi_value}\n")
            if result["Failed Criteria"]:
                file.write("  Missed Criteria:\n")
                for criteria in result["Failed Criteria"]:
                    file.write(f"    - {criteria}\n")
            file.write("\n")

    print(
        f"Filtered results saved to {output_file} "
        f"({len(filtered_results)} names, {skipped_universe} universe skips, "
        f"{skipped_overbought} overbought skips)."
    )
    return filtered_results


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
