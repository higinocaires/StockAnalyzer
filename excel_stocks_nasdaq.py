import yfinance as yf
import pandas as pd
import requests
from io import StringIO
import time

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

        # Debugging: Print available columns
        print(f"Columns in the dataset: {df.columns.tolist()}")

        if 'Symbol' not in df.columns:
            raise ValueError("Expected column 'Symbol' not found in the dataset.")

        return df[['Symbol']]
    except Exception as e:
        print(f"Error fetching NASDAQ list: {e}")
        return pd.DataFrame(columns=['Symbol'])

def get_stock_sector(ticker):
    """
    Fetch sector information for a given stock ticker using Yahoo Finance.
    """
    try:
        stock = yf.Ticker(ticker)
        sector = stock.info.get("sector", "Unknown")  # Default to 'Unknown' if sector is missing
        return sector
    except Exception as e:
        print(f"Error fetching sector for {ticker}: {e}")
        return "Unknown"

def calculate_rsi(data, period=14):
    """
    Calculate the Relative Strength Index (RSI) for the given stock data.
    """
    delta = data['Close'].diff(1)
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.iloc[-1]  # Latest RSI value

def process_stock_data_in_chunks(stock_df, chunk_size=50, output_file="processed_nasdaq_stock_data.csv"):
    """
    Process stock data in chunks, calculating various metrics for each stock.
    """
    results = []
    stock_list = stock_df['Symbol'].tolist()

    for i in range(0, len(stock_list), chunk_size):
        chunk = stock_list[i:i + chunk_size]
        print(f"Processing chunk {i // chunk_size + 1} of {len(stock_list) // chunk_size + 1}...")

        for ticker in chunk:
            try:
                print(f"Processing {ticker}...")
                stock = yf.Ticker(ticker)
                
                # Check if the stock is an ETF by inspecting 'quoteType'
                if stock.info.get('quoteType') == 'ETF':
                    print(f"{ticker} is an ETF, skipping...")
                    continue  # Skip ETFs

                hist = stock.history(period="1y")

                if hist.empty:
                    print(f"{ticker}: possibly delisted; no price data found (period=1y). Skipping this ticker.")
                    continue  # Skip delisted stocks with no data for the last year

                rsi = calculate_rsi(hist)
                info = stock.info
                sector = info.get("sector", "Unknown")  # Fetch sector information

                # Handle Debt-to-Equity ratio as a ratio (not percentage)
                debt_to_equity = info.get("debtToEquity")
                if debt_to_equity is not None and debt_to_equity > 1:  # Ensure it's not a percentage
                    debt_to_equity = debt_to_equity / 100  # Convert percentage to ratio if necessary

                results.append({
                    "Ticker": ticker,
                    "Sector": sector,  # Add sector info
                    "Price": info.get("currentPrice"),
                    "P/E Ratio": info.get("trailingPE"),
                    "ROE (%)": info.get("returnOnEquity") * 100 if info.get("returnOnEquity") else None,
                    "Debt-to-Equity Ratio": debt_to_equity,  # This is now in ratio form
                    "Revenue Growth (%)": info.get("revenueGrowth") * 100 if info.get("revenueGrowth") else None,
                    "RSI": rsi
                })
            except Exception as e:
                print(f"Error processing {ticker}: {e}")

        # Wait for a short time to avoid API rate-limiting
        time.sleep(30)  # Sleep for 30 seconds between chunks

    # Convert the results into a DataFrame
    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False)
    print(f"Processed data saved to {output_file}.")

if __name__ == "__main__":
    stock_df = fetch_nasdaq_stock_list()
    if not stock_df.empty:
        process_stock_data_in_chunks(stock_df)
    else:
        print("No NASDAQ stocks to process.")


