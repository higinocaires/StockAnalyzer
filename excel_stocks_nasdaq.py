import time
from io import StringIO

import pandas as pd
import requests
import yfinance as yf

from fundamentals import extract_stock_metrics
from indicators import calculate_rsi
from universe import universe_rejection_reason


def fetch_nasdaq_stock_list():
    """
    Fetches the NASDAQ stock list.
    Returns a DataFrame containing the Symbol column.
    """
    try:
        url = "https://raw.githubusercontent.com/datasets/nasdaq-listings/main/data/nasdaq-listed-symbols.csv"
        response = requests.get(url)
        response.raise_for_status()
        data = StringIO(response.text)
        df = pd.read_csv(data)

        print(f"Columns in the dataset: {df.columns.tolist()}")

        if "Symbol" not in df.columns:
            raise ValueError("Expected column 'Symbol' not found in the dataset.")

        return df[["Symbol"]]
    except Exception as e:
        print(f"Error fetching NASDAQ list: {e}")
        return pd.DataFrame(columns=["Symbol"])


def process_stock_data_in_chunks(
    stock_df, chunk_size=50, output_file="processed_nasdaq_stock_data.csv"
):
    """
    Process stock data in chunks, keeping only liquid, non-fund names.
    """
    results = []
    skipped = 0
    stock_list = stock_df["Symbol"].tolist()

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
                        f"{ticker}: possibly delisted; no price data found (period=1y). Skipping this ticker."
                    )
                    skipped += 1
                    continue

                rsi = calculate_rsi(hist)
                metrics = extract_stock_metrics(
                    ticker, info, info.get("sector", "Unknown"), rsi
                )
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
    stock_df = fetch_nasdaq_stock_list()
    if not stock_df.empty:
        process_stock_data_in_chunks(stock_df)
    else:
        print("No NASDAQ stocks to process.")
