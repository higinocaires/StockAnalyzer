from fundamentals import as_percent, debt_to_equity_ratio, extract_stock_metrics, is_missing


def test_is_missing_treats_none_nan_and_inf_as_unknown():
    assert is_missing(None) is True
    assert is_missing(float("nan")) is True
    assert is_missing(float("inf")) is True
    assert is_missing(0) is False
    assert is_missing(12.5) is False


def test_debt_to_equity_converts_yahoo_percent_to_ratio():
    assert debt_to_equity_ratio(150) == 1.5
    assert debt_to_equity_ratio(None) is None
    assert debt_to_equity_ratio(float("nan")) is None


def test_as_percent_keeps_zero():
    assert as_percent(0.0) == 0.0
    assert as_percent(0.15) == 15.0
    assert as_percent(None) is None


def test_extract_stock_metrics_uses_fallback_price_and_volume():
    info = {
        "regularMarketPrice": 25.0,
        "averageDailyVolume10Day": 800_000,
        "marketCap": 5_000_000_000,
        "quoteType": "EQUITY",
        "trailingPE": 18.0,
        "returnOnEquity": 0.20,
        "debtToEquity": 80.0,
        "revenueGrowth": 0.12,
        "sector": "Technology",
    }
    row = extract_stock_metrics("TEST", info, None, rsi=40.0)
    assert row["Price"] == 25.0
    assert row["Avg Volume"] == 800_000
    assert row["ROE (%)"] == 20.0
    assert row["Debt-to-Equity Ratio"] == 0.8
    assert row["Revenue Growth (%)"] == 12.0
    assert row["Sector"] == "Technology"
