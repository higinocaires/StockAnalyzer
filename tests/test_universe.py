from universe import (
    MIN_DOLLAR_VOLUME,
    MIN_MARKET_CAP,
    MIN_PRICE,
    row_universe_rejection_reason,
    universe_rejection_reason,
)
import pandas as pd


def _liquid_large_cap(**overrides):
    values = {
        "price": 50.0,
        "market_cap": 10_000_000_000,
        "average_volume": 1_000_000,
        "quote_type": "EQUITY",
    }
    values.update(overrides)
    return values


def test_liquid_large_equity_passes():
    assert universe_rejection_reason(**_liquid_large_cap()) is None


def test_rejects_etf():
    reason = universe_rejection_reason(**_liquid_large_cap(quote_type="ETF"))
    assert reason is not None
    assert "ETF" in reason


def test_rejects_low_price():
    reason = universe_rejection_reason(**_liquid_large_cap(price=MIN_PRICE - 0.01))
    assert reason is not None
    assert "price" in reason


def test_rejects_small_market_cap():
    reason = universe_rejection_reason(
        **_liquid_large_cap(market_cap=MIN_MARKET_CAP - 1)
    )
    assert reason is not None
    assert "market cap" in reason


def test_rejects_thin_dollar_volume():
    thin_volume = (MIN_DOLLAR_VOLUME / 50.0) - 1
    reason = universe_rejection_reason(
        **_liquid_large_cap(average_volume=thin_volume)
    )
    assert reason is not None
    assert "dollar volume" in reason


def test_rejects_missing_market_cap():
    reason = universe_rejection_reason(**_liquid_large_cap(market_cap=None))
    assert reason is not None


def test_row_filter_skips_old_csvs_without_new_columns():
    row = pd.Series({"Ticker": "AAPL", "Price": 1.0, "Sector": "Technology"})
    assert row_universe_rejection_reason(row) is None


def test_row_filter_applies_when_new_columns_exist():
    row = pd.Series(
        {
            "Ticker": "JUNK",
            "Price": 1.0,
            "Market Cap": 1_000_000,
            "Avg Volume": 100,
            "Quote Type": "EQUITY",
        }
    )
    assert row_universe_rejection_reason(row) is not None
