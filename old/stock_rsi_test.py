import yfinance as yf
import pandas as pd
import datetime as dt
import schedule
import time
import requests

# Global constants
SECTOR_THRESHOLDS = {
    "Technology": {"P/E_MAX": 30, "D/E_MAX": 1.5, "ROE_MIN": 10, "REV_GROWTH_MIN": 15},
    "Utilities": {"P/E_MAX": 20, "D/E_MAX": 2.0, "ROE_MIN": 5, "REV_GROWTH_MIN": 5},
    "Default": {"P/E_MAX": 25, "D/E_MAX": 1.0, "ROE_MIN": 10, "REV_GROWTH_MIN": 10},  # Default thresholds
}

# Fetch stock list (example for NASDAQ)
def fetch_stock_list():
    try:
        url = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/master/data/constituents.csv"
        response = requests.get(url)
        response.raise_for_status()
        data = response.text
        stock_list = [line.split(",")[0] for line in data.splitlines()[1:]]  # Extract symbols
        return [stock for stock in stock_list if isinstance(stock, str) and stock.isalnum()]
    except Exception as e:
        print(f"Error fetching stock list: {e}")
        return []

# RSI calculation function
def calculate_rsi(data, period=14):
    delta = data['Close'].diff(1)
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    data['RSI'] = 100 - (100 / (1 + rs))
    return data

# Analyze individual stock
def screen_stock(ticker):
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        if not info or "currentPrice" not in info:
            print(f"$ {ticker}: No price data found; skipping.")
            return None

        price = info.get("currentPrice", None)
        pe_ratio = info.get("trailingPE", None)
        roe = info.get("returnOnEquity", None)
        debt_to_equity = info.get("debtToEquity", None)
        revenue_growth = info.get("revenueGrowth", None)

        # Convert Debt-to-Equity to ratio if in percentage
        if debt_to_equity is not None:
            debt_to_equity /= 100
        
        # Convert Revenue Growth to percentage
        if revenue_growth is not None:
            revenue_growth *= 100

        sector = info.get("sector", "Default")
        thresholds = SECTOR_THRESHOLDS.get(sector, SECTOR_THRESHOLDS["Default"])
        
        # Debugging: Print exclusion reasons
        if pe_ratio is None or pe_ratio > thresholds["P/E_MAX"]:
            print(f"$ {ticker}: P/E ratio ({pe_ratio}) exceeds {thresholds['P/E_MAX']}.")
        if roe is None or roe * 100 < thresholds["ROE_MIN"]:
            print(f"$ {ticker}: ROE ({roe}) below {thresholds['ROE_MIN']}%.")
        if debt_to_equity is None or debt_to_equity > thresholds["D/E_MAX"]:
            print(f"$ {ticker}: Debt-to-Equity ratio ({debt_to_equity}) exceeds {thresholds['D/E_MAX']}.")
        if revenue_growth is None or revenue_growth < thresholds["REV_GROWTH_MIN"]:
            print(f"$ {ticker}: Revenue Growth ({revenue_growth}) below {thresholds['REV_GROWTH_MIN']}%.")

        if (
            pe_ratio is not None and pe_ratio <= thresholds["P/E_MAX"]
            and roe is not None and roe * 100 >= thresholds["ROE_MIN"]
            and debt_to_equity is not None and debt_to_equity <= thresholds["D/E_MAX"]
            and revenue_growth is not None and revenue_growth >= thresholds["REV_GROWTH_MIN"]
        ):
            return {
                    "Ticker": ticker,
                    "Price": price,
                    "P/E Ratio": pe_ratio,
                    "ROE": roe * 100 if roe else None,  # Convert to percentage
                    "Debt-to-Equity": debt_to_equity,
                    "Revenue Growth (YoY)": revenue_growth,
                    "Sector P/E_MAX": thresholds["P/E_MAX"],
                    "Sector ROE_MIN": thresholds["ROE_MIN"],
                    "Sector D/E_MAX": thresholds["D/E_MAX"],
                    "Sector REV_GROWTH_MIN": thresholds["REV_GROWTH_MIN"],
                }   
        else:
            return None
    except Exception as e:
        print(f"$ {ticker}: Failed to analyze stock. Reason: {e}")
        return None


# Analyze stocks in chunks
def analyze_stocks_in_chunks(stock_list, chunk_size=50, delay=60):
    results = []
    for i in range(0, len(stock_list), chunk_size):
        chunk = stock_list[i:i + chunk_size]
        print(f"Analyzing chunk {i // chunk_size + 1} of {len(stock_list) // chunk_size + 1}...")
        for ticker in chunk:
            result = screen_stock(ticker)
            if result:
                results.append(result)
        time.sleep(delay)  # Pause to avoid throttling
    return results

# Save results to file
def save_results_to_file(results, filename="stock_analysis.txt"):
    try:
        with open(filename, "w") as file:
            for result in results:
                file.write(
                    f"Ticker: {result['Ticker']} ({result['Price']})\n"
                    f"  * P/E Ratio: {result['P/E Ratio']} (Threshold: {result['Sector P/E_MAX']})\n"
                    f"  * ROE: {result['ROE']:.2f}% (Threshold: {result['Sector ROE_MIN']}%)\n"
                    f"  * Debt-to-Equity: {result['Debt-to-Equity']:.2f} (Threshold: {result['Sector D/E_MAX']})\n"
                    f"  * Revenue Growth: {result['Revenue Growth (YoY)']:.2f}% (Threshold: {result['Sector REV_GROWTH_MIN']}%)\n"
                    f"  * RSI: {result['RSI']:.2f} (Oversold: <30)\n\n"
                )
        print(f"Results saved to {filename}.")
    except Exception as e:
        print(f"Error saving results: {e}")


# Run daily analysis
def run_daily_analysis():
    stock_list = fetch_stock_list()
    if not stock_list:
        print("No stocks to analyze. Exiting.")
        return

    results = analyze_stocks_in_chunks(stock_list, chunk_size=50, delay=60)
    if results:
        save_results_to_file(results, filename="stock_analysis.txt")
    else:
        print("No stocks met the criteria for analysis today.")

# Entry point
if __name__ == "__main__":
    run_daily_analysis()
