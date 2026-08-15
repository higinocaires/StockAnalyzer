"""Sector-relative scores computed from the current snapshot."""

import pandas as pd

from fundamentals import is_missing
from sectors import WEAK_VALUE_SECTORS, canonical_sector

PE_COL = "P/E Ratio"
ROE_COL = "ROE (%)"
GROWTH_COL = "Revenue Growth (%)"
DE_COL = "Debt-to-Equity Ratio"
PEER_SECTOR_COL = "Peer Sector"

MAX_PE = 200
MIN_PEERS = 3


def clean_pe(value):
    """Usable trailing P/E, or None if missing / junk."""
    if is_missing(value):
        return None
    number = float(value)
    if number <= 0 or number >= MAX_PE:
        return None
    return number


def clean_finite(value):
    if is_missing(value):
        return None
    return float(value)


def peer_score(value, peer_values, lower_is_better):
    """
    0-100 score vs peers. 100 = best in the group.

    Lower P/E is better. Higher ROE and growth are better.
    """
    peers = [item for item in peer_values if item is not None]
    if value is None or len(peers) < MIN_PEERS:
        return None
    series = pd.Series(peers, dtype=float)
    if lower_is_better:
        return 100.0 * float((series > value).mean())
    return 100.0 * float((series < value).mean())


def value_label(pe, p25, median):
    if pe is None or p25 is None or median is None:
        return "unknown"
    if pe <= p25:
        return "cheap"
    if pe <= median:
        return "fair"
    return "rich"


def higher_is_better_label(value, median, p75):
    """Label ROE / growth vs sector: strong, ok, or weak."""
    if value is None or median is None or p75 is None:
        return "unknown"
    if value >= p75:
        return "strong"
    if value >= median:
        return "ok"
    return "weak"


def leverage_label(value, median):
    """Lower debt-to-equity is better, except we only tag non-bank sectors."""
    if value is None or median is None:
        return "unknown"
    if value <= median:
        return "lower"
    return "higher"


def add_peer_sector(df):
    out = df.copy()
    out[PEER_SECTOR_COL] = out["Sector"].map(canonical_sector)
    return out


def _cleaned_column(df, column, cleaner):
    if column not in df.columns:
        return []
    return [cleaner(value) for value in df[column]]


def _sector_values(df, sector, column, cleaner):
    if column not in df.columns:
        return []
    mask = df[PEER_SECTOR_COL] == sector
    return [cleaner(value) for value in df.loc[mask, column]]


def _stats_from_values(values):
    usable = [value for value in values if value is not None]
    if len(usable) < MIN_PEERS:
        return None
    series = pd.Series(usable, dtype=float)
    return {
        "values": usable,
        "p25": float(series.quantile(0.25)),
        "median": float(series.median()),
        "p75": float(series.quantile(0.75)),
        "count": len(usable),
    }


def build_sector_stats(df):
    """
    Per-sector distributions from this run.

    If a sector has fewer than MIN_PEERS usable P/Es, fall back to the
    full-file distribution so a tiny group still has a bar.
    """
    index_pe = _stats_from_values(_cleaned_column(df, PE_COL, clean_pe))
    index_roe = _stats_from_values(_cleaned_column(df, ROE_COL, clean_finite))
    index_growth = _stats_from_values(_cleaned_column(df, GROWTH_COL, clean_finite))
    index_de = _stats_from_values(_cleaned_column(df, DE_COL, clean_finite))

    stats = {}
    for sector in sorted(df[PEER_SECTOR_COL].dropna().unique()):
        pe = _stats_from_values(_sector_values(df, sector, PE_COL, clean_pe)) or index_pe
        roe = _stats_from_values(_sector_values(df, sector, ROE_COL, clean_finite)) or index_roe
        growth = (
            _stats_from_values(_sector_values(df, sector, GROWTH_COL, clean_finite))
            or index_growth
        )
        de = _stats_from_values(_sector_values(df, sector, DE_COL, clean_finite)) or index_de
        stats[sector] = {"pe": pe, "roe": roe, "growth": growth, "de": de}
    return stats


def score_row(row, stats):
    sector = row.get(PEER_SECTOR_COL) or canonical_sector(row.get("Sector"))
    sector_stats = stats.get(sector)
    if sector_stats is None:
        return None

    pe = clean_pe(row.get(PE_COL))
    roe = clean_finite(row.get(ROE_COL))
    growth = clean_finite(row.get(GROWTH_COL))
    de = clean_finite(row.get(DE_COL))

    pe_stats = sector_stats["pe"]
    roe_stats = sector_stats["roe"]
    growth_stats = sector_stats["growth"]
    de_stats = sector_stats.get("de")

    value_score = peer_score(pe, pe_stats["values"], lower_is_better=True) if pe_stats else None
    quality_score = (
        peer_score(roe, roe_stats["values"], lower_is_better=False) if roe_stats else None
    )
    growth_score = (
        peer_score(growth, growth_stats["values"], lower_is_better=False)
        if growth_stats
        else None
    )

    parts = [item for item in (value_score, quality_score, growth_score) if item is not None]
    composite = sum(parts) / len(parts) if parts else None

    return {
        "peer_sector": sector,
        "pe": pe,
        "roe": roe,
        "growth": growth,
        "de": de,
        "value_score": value_score,
        "quality_score": quality_score,
        "growth_score": growth_score,
        "composite": composite,
        "value_label": value_label(
            pe,
            pe_stats["p25"] if pe_stats else None,
            pe_stats["median"] if pe_stats else None,
        ),
        "quality_label": higher_is_better_label(
            roe,
            roe_stats["median"] if roe_stats else None,
            roe_stats["p75"] if roe_stats else None,
        ),
        "growth_label": higher_is_better_label(
            growth,
            growth_stats["median"] if growth_stats else None,
            growth_stats["p75"] if growth_stats else None,
        ),
        "leverage_label": leverage_label(de, de_stats["median"] if de_stats else None),
        "pe_p25": pe_stats["p25"] if pe_stats else None,
        "pe_median": pe_stats["median"] if pe_stats else None,
        "roe_median": roe_stats["median"] if roe_stats else None,
        "growth_median": growth_stats["median"] if growth_stats else None,
        "de_median": de_stats["median"] if de_stats else None,
        "weak_value_metric": sector in WEAK_VALUE_SECTORS,
    }
