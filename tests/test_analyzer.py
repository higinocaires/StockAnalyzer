import math

from stock_analyzer_comparing import evaluate_row, get_sector_thresholds, rsi_signal


def _passing_tech_row(**overrides):
    row = {
        "Ticker": "GOOD",
        "Sector": "Technology",
        "P/E Ratio": 20.0,
        "ROE (%)": 20.0,
        "Debt-to-Equity Ratio": 0.5,
        "Revenue Growth (%)": 20.0,
        "RSI": 55.0,
    }
    row.update(overrides)
    return row


def test_passing_stock_has_no_failed_criteria():
    assert evaluate_row(_passing_tech_row()) == []


def test_missing_pe_is_a_fail_not_a_pass():
    failed = evaluate_row(_passing_tech_row(**{"P/E Ratio": float("nan")}))
    assert any("P/E Ratio" in item and "missing" in item for item in failed)


def test_missing_roe_zero_is_not_treated_as_missing():
    failed = evaluate_row(_passing_tech_row(**{"ROE (%)": 0.0}))
    assert any("ROE" in item and "missing" not in item for item in failed)


def test_nan_comparisons_no_longer_silently_pass():
    failed = evaluate_row(
        _passing_tech_row(
            **{
                "P/E Ratio": math.nan,
                "ROE (%)": math.nan,
                "Debt-to-Equity Ratio": math.nan,
                "Revenue Growth (%)": math.nan,
                "RSI": math.nan,
            }
        )
    )
    assert len(failed) == 4
    assert all("missing / unknown" in item for item in failed)


def test_expensive_stock_fails_pe():
    failed = evaluate_row(_passing_tech_row(**{"P/E Ratio": 45.0}))
    assert any("P/E Ratio" in item and "45" in item for item in failed)


def test_unknown_sector_uses_default_thresholds():
    thresholds = get_sector_thresholds("Energy")
    assert thresholds == get_sector_thresholds("Default")


def test_gics_aliases_use_tech_and_healthcare_thresholds():
    assert get_sector_thresholds("Information Technology") == get_sector_thresholds(
        "Technology"
    )
    assert get_sector_thresholds("Health Care") == get_sector_thresholds("Healthcare")


def test_rsi_overbought_is_a_veto_signal():
    assert rsi_signal(70) == "overbought"
    assert rsi_signal(85) == "overbought"


def test_rsi_oversold_is_a_flag_not_a_fundamental_fail():
    assert rsi_signal(25) == "oversold"
    failed = evaluate_row(_passing_tech_row(RSI=25.0))
    assert failed == []
    assert not any("RSI" in item for item in failed)


def test_normal_rsi_is_ok():
    assert rsi_signal(55) == "ok"


def test_missing_rsi_is_unknown_not_a_fundamental_fail():
    assert rsi_signal(float("nan")) == "unknown"
    failed = evaluate_row(_passing_tech_row(RSI=float("nan")))
    assert failed == []
