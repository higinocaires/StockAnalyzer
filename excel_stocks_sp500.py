import time
from io import StringIO

import pandas as pd
import requests
import yfinance as yf

from fundamentals import extract_stock_metrics
from indicators import calculate_rsi
from universe import universe_rejection_reason


def fetch_sp500_stock_list():
    """
    Fetches the S&P 500 stock list along with their sectors.
    Returns a DataFrame containing the Symbol and GICS Sector columns.
    """
    try:
        url = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/master/data/constituents.csv"
        response = requests.get(url)
        response.raise_for_status()
        data = StringIO(response.text)
        df = pd.read_csv(data)

        print(f"Columns in the dataset: {df.columns.tolist()}")

        if "Symbol" not in df.columns or "GICS Sector" not in df.columns:
            raise ValueError(
                "Expected columns 'Symbol' and 'GICS Sector' not found in the dataset."
            )

        return df
    except Exception as e:
        print(f"Error fetching S&P 500 list: {e}")
        return pd.DataFrame(columns=["Symbol", "GICS Sector"])


def process_stock_data_in_chunks(
    stock_df, chunk_size=50, output_file="processed_stock_data.csv"
):
    """
    Process stock data in chunks, keeping only liquid, non-fund names.
    """
    results = []
    skipped = 0
    stock_list = stock_df["Symbol"].tolist()
    sector_dict = stock_df.set_index("Symbol")["GICS Sector"].to_dict()

    for i in range(0, len(stock_list), chunk_size):
        chunk = stock_list[i : i + chunk_size]
        print(
            f"Processing chunk {i // chunk_size + 1} of {len(stock_list) // chunk_size + 1}..."
        )

        for ticker in chunk:
            try:
                print(f"Processing {ticker}...")
                stock = yf.Ticker(ticker)
                info = stock.info
                hist = stock.history(period="1y")

                if hist.empty:
                    print(
                        f"Error processing {ticker}: No data returned for period='1y'. Trying max period."
                    )
                    hist = stock.history(period="max")

                if hist.empty:
                    print(
                        f"Error processing {ticker}: No data returned for period='max'. Skipping this ticker."
                    )
                    skipped += 1
                    continue

                rsi = calculate_rsi(hist)
                sector = sector_dict.get(ticker, info.get("sector", "Unknown"))
                metrics = extract_stock_metrics(ticker, info, sector, rsi)
                reason = universe_rejection_reason(
                    price=metrics["Price"],
                    market_cap=metrics["Market Cap"],
                    average_volume=metrics["Avg Volume"],
                    quote_type=metrics["Quote Type"],
                )
                if reason:
                    print(f"{ticker}: skipped ({reason})")
                    skipped += 1
                    continue

                results.append(metrics)
            except Exception as e:
                print(f"Error processing {ticker}: {e}")
                skipped += 1

        time.sleep(30)

    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False)
    print(
        f"Processed data saved to {output_file}. Kept {len(results)} names, skipped {skipped}."
    )


if __name__ == "__main__":
    stock_df = fetch_sp500_stock_list()
    if not stock_df.empty:
        process_stock_data_in_chunks(stock_df)
    else:
        print("No S&P 500 stocks to process.")
