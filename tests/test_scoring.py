import pandas as pd

from scoring import (
    add_peer_sector,
    build_sector_stats,
    clean_pe,
    higher_is_better_label,
    peer_score,
    score_row,
    value_label,
)


def test_clean_pe_drops_missing_and_junk():
    assert clean_pe(None) is None
    assert clean_pe(float("nan")) is None
    assert clean_pe(-5) is None
    assert clean_pe(1701) is None
    assert clean_pe(18.5) == 18.5


def test_lower_pe_scores_higher():
    peers = [10.0, 20.0, 30.0, 40.0]
    assert peer_score(10.0, peers, lower_is_better=True) > peer_score(
        40.0, peers, lower_is_better=True
    )


def test_same_pe_is_cheap_in_tech_and_rich_in_energy():
    df = pd.DataFrame(
        [
            {"Ticker": "T1", "Sector": "Information Technology", "P/E Ratio": 32, "ROE (%)": 20, "Revenue Growth (%)": 15},
            {"Ticker": "T2", "Sector": "Information Technology", "P/E Ratio": 40, "ROE (%)": 18, "Revenue Growth (%)": 12},
            {"Ticker": "T3", "Sector": "Information Technology", "P/E Ratio": 55, "ROE (%)": 16, "Revenue Growth (%)": 10},
            {"Ticker": "T4", "Sector": "Information Technology", "P/E Ratio": 70, "ROE (%)": 14, "Revenue Growth (%)": 8},
            {"Ticker": "E1", "Sector": "Energy", "P/E Ratio": 12, "ROE (%)": 15, "Revenue Growth (%)": 5},
            {"Ticker": "E2", "Sector": "Energy", "P/E Ratio": 16, "ROE (%)": 12, "Revenue Growth (%)": 4},
            {"Ticker": "E3", "Sector": "Energy", "P/E Ratio": 20, "ROE (%)": 10, "Revenue Growth (%)": 3},
            {"Ticker": "E4", "Sector": "Energy", "P/E Ratio": 32, "ROE (%)": 8, "Revenue Growth (%)": 2},
        ]
    )
    df = add_peer_sector(df)
    stats = build_sector_stats(df)

    tech = score_row(df.iloc[0], stats)
    energy = score_row(df.iloc[7], stats)
    assert tech["pe"] == energy["pe"] == 32
    assert tech["value_score"] > energy["value_score"]
    assert tech["value_label"] in {"cheap", "fair"}
    assert energy["value_label"] == "rich"


def test_yahoo_technology_joins_gics_tech_peers():
    df = pd.DataFrame(
        [
            {"Ticker": "A", "Sector": "Technology", "P/E Ratio": 20, "ROE (%)": 20, "Revenue Growth (%)": 10},
            {"Ticker": "B", "Sector": "Information Technology", "P/E Ratio": 30, "ROE (%)": 15, "Revenue Growth (%)": 8},
            {"Ticker": "C", "Sector": "Information Technology", "P/E Ratio": 40, "ROE (%)": 10, "Revenue Growth (%)": 6},
        ]
    )
    df = add_peer_sector(df)
    assert set(df["Peer Sector"]) == {"Information Technology"}
    stats = build_sector_stats(df)
    assert stats["Information Technology"]["pe"]["count"] == 3


def test_value_label_uses_sector_percentiles():
    assert value_label(12, p25=15, median=20) == "cheap"
    assert value_label(18, p25=15, median=20) == "fair"
    assert value_label(25, p25=15, median=20) == "rich"


def test_quality_and_growth_labels_vs_sector():
    assert higher_is_better_label(20, median=12, p75=18) == "strong"
    assert higher_is_better_label(13, median=12, p75=18) == "ok"
    assert higher_is_better_label(8, median=12, p75=18) == "weak"
