"""Yahoo Finance field normalization and missing-value handling."""

import math

import pandas as pd


def is_missing(value):
    """True when a metric is unknown (None, NaN, or non-finite)."""
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        return False
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return False
    return not math.isfinite(numeric)


def debt_to_equity_ratio(yahoo_debt_to_equity):
    """
    Convert Yahoo's debtToEquity figure to a ratio.

    Yahoo reports this as a percent-style number (e.g. 150 means 1.50).
    """
    if is_missing(yahoo_debt_to_equity):
        return None
    return float(yahoo_debt_to_equity) / 100.0


def as_percent(yahoo_ratio):
    """Convert a Yahoo decimal ratio (0.12) to percent (12.0)."""
    if is_missing(yahoo_ratio):
        return None
    return float(yahoo_ratio) * 100.0


def extract_stock_metrics(ticker, info, sector, rsi):
    """Build one processed-data row from Yahoo info plus computed RSI."""
    price = info.get("currentPrice")
    if is_missing(price):
        price = info.get("regularMarketPrice")

    average_volume = info.get("averageVolume")
    if is_missing(average_volume):
        average_volume = info.get("averageDailyVolume10Day")

    return {
        "Ticker": ticker,
        "Sector": sector or info.get("sector") or "Unknown",
        "Price": price,
        "Market Cap": info.get("marketCap"),
        "Avg Volume": average_volume,
        "Quote Type": info.get("quoteType"),
        "P/E Ratio": info.get("trailingPE"),
        "ROE (%)": as_percent(info.get("returnOnEquity")),
        "Debt-to-Equity Ratio": debt_to_equity_ratio(info.get("debtToEquity")),
        "Revenue Growth (%)": as_percent(info.get("revenueGrowth")),
        "RSI": rsi,
    }
