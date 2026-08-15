import pandas as pd

from stock_analyzer_comparing import analyze_processed_data


def test_watchlist_drops_overbought_and_incomplete_scores(tmp_path):
    df = pd.DataFrame(
        [
            {
                "Ticker": "CHEAP",
                "Sector": "Energy",
                "Price": 20,
                "P/E Ratio": 10,
                "ROE (%)": 20,
                "Revenue Growth (%)": 15,
                "RSI": 50,
            },
            {
                "Ticker": "RICH",
                "Sector": "Energy",
                "Price": 20,
                "P/E Ratio": 40,
                "ROE (%)": 5,
                "Revenue Growth (%)": 1,
                "RSI": 50,
            },
            {
                "Ticker": "MID",
                "Sector": "Energy",
                "Price": 20,
                "P/E Ratio": 18,
                "ROE (%)": 12,
                "Revenue Growth (%)": 8,
                "RSI": 50,
            },
            {
                "Ticker": "HOT",
                "Sector": "Energy",
                "Price": 20,
                "P/E Ratio": 11,
                "ROE (%)": 25,
                "Revenue Growth (%)": 20,
                "RSI": 80,
            },
            {
                "Ticker": "PEONLY",
                "Sector": "Energy",
                "Price": 20,
                "P/E Ratio": 9,
                "ROE (%)": None,
                "Revenue Growth (%)": None,
                "RSI": 50,
            },
        ]
    )
    source = tmp_path / "snap.csv"
    dest = tmp_path / "out.txt"
    df.to_csv(source, index=False)

    watchlist = analyze_processed_data(str(source), str(dest), watchlist_size=5)
    tickers = [item["Ticker"] for item in watchlist]
    assert "HOT" not in tickers
    assert "PEONLY" not in tickers
    assert tickers[0] == "CHEAP"
    assert "RICH" in tickers
