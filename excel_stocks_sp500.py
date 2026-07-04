import yfinance as yf
import pandas as pd
import requests
from io import StringIO
import time

def fetch_sp500_stock_list():
    """
    Fetches the S&P 500 stock list along with their sectors.
    Returns a DataFrame containing the Symbol and GICS Sector columns.
    """
    try:
        url = "https://datahub.io/core/s-and-p-500-companies/r/constituents.csv"
        response = requests.get(url)
        response.raise_for_status()
        data = StringIO(response.text)
        df = pd.read_csv(data)

        # Debugging: Print available columns
        print(f"Columns in the dataset: {df.columns.tolist()}")

        if 'Symbol' not in df.columns or 'GICS Sector' not in df.columns:
            raise ValueError("Expected columns 'Symbol' and 'GICS Sector' not found in the dataset.")

        return df
    except Exception as e:
        print(f"Error fetching S&P 500 list: {e}")
        return pd.DataFrame(columns=['Symbol', 'GICS Sector'])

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

def process_stock_data_in_chunks(stock_df, chunk_size=50, output_file="processed_stock_data.csv"):
    """
    Process stock data in chunks, calculating various metrics for each stock.
    """
    results = []
    stock_list = stock_df['Symbol'].tolist()
    sector_dict = stock_df.set_index('Symbol')['GICS Sector'].to_dict()  # Map Symbols to their GICS Sectors

    for i in range(0, len(stock_list), chunk_size):
        chunk = stock_list[i:i + chunk_size]
        print(f"Processing chunk {i // chunk_size + 1} of {len(stock_list) // chunk_size + 1}...")

        for ticker in chunk:
            try:
                print(f"Processing {ticker}...")
                stock = yf.Ticker(ticker)
                hist = stock.history(period="1y")

                if hist.empty:
                    print(f"Error processing {ticker}: No data returned for period='1y'. Trying max period.")
                    hist = stock.history(period="max")  # Fallback to "max" if 1y fails

                if hist.empty:
                    print(f"Error processing {ticker}: No data returned for period='max'. Skipping this ticker.")
                    continue  # Skip if no data is returned for both periods

                rsi = calculate_rsi(hist)
                info = stock.info

                # Handle Debt-to-Equity ratio as a ratio (not percentage)
                debt_to_equity = info.get("debtToEquity")
                if debt_to_equity is not None and debt_to_equity > 1:  # Ensure it's not a percentage
                    debt_to_equity = debt_to_equity / 100  # Convert percentage to ratio if necessary

                results.append({
                    "Ticker": ticker,
                    "Sector": sector_dict.get(ticker, "Unknown"),  # Add sector info using the 'GICS Sector' column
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
    stock_df = fetch_sp500_stock_list()
    if not stock_df.empty:
        process_stock_data_in_chunks(stock_df)
    else:
        print("No S&P 500 stocks to process.")


