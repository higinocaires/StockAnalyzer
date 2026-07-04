import yfinance as yf
import pandas as pd
import datetime as dt
import schedule
import time

# Thresholds for analysis
FUNDAMENTAL_THRESHOLDS = {"P/E_MAX": 20, "EPS_GROWTH_MIN": 0.1}
TECHNICAL_THRESHOLDS = {"RSI_MAX": 30}

# Fetch S&P 500 stocks dynamically
"""def get_sp500_stocks():
    url ="https://raw.githubusercontent.com/datasets/s-and-p-500-companies/master/data/constituents.csv"
    try:
        sp500_data = pd.read_csv(url)
        return sp500_data['Symbol'].tolist()
    except Exception as e:
        print(f"Error fetching S&P 500 stocks: {e}")
        return []"""

def get_nasdaq_stocks():
    url = "https://raw.githubusercontent.com/datasets/nasdaq-listings/main/data/nasdaq-listed-symbols.csv"
    try:
        data = pd.read_csv(url)
        return data['Symbol'].tolist()  # Assuming 'Symbol' is the column with stock tickers
    except Exception as e:
        print(f"Error fetching NASDAQ stocks: {e}")
        return []


# Fetch stock data
def get_stock_data(ticker, period="1y", interval="1d"):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period, interval=interval)
        if hist.empty:
            return None
        return hist
    except Exception as e:
        print(f"Error fetching data for {ticker}: {e}")
        return None

# Calculate RSI
def calculate_rsi(data, period=14):
    delta = data['Close'].diff(1)
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    data['RSI'] = 100 - (100 / (1 + rs))
    return data

# Fetch fundamentals
def fetch_fundamentals(ticker):
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        return {"P/E": info.get("forwardPE", float("nan")), "EPS_GROWTH": info.get("earningsGrowth", float("nan"))}
    except Exception as e:
        print(f"Error fetching fundamentals for {ticker}: {e}")
        return None

#Stocks prices
def get_stock_price(ticker):
    try:
        stock = yf.Ticker(ticker)
        price = stock.history(period="1d")['Close'].iloc[-1]  # Get the most recent closing price
        return price
    except Exception as e:
        print(f"Error fetching price for {ticker}: {e}")
        return None

# Screen stock
def screen_stock(ticker):
    reasons = []
    data = get_stock_data(ticker)
    if data is None or data.empty:
        return None

    # Technical indicators
    data = calculate_rsi(data)
    fundamentals = fetch_fundamentals(ticker)
    if fundamentals is None:
        return None

    # Fetch current price
    price = get_stock_price(ticker)
    if price is None:
        return None  # If we couldn't fetch the price, don't include the stock

    # Safely parse P/E ratio
    try:
        pe_ratio = float(fundamentals["P/E"])  # Convert P/E to float
    except (ValueError, TypeError):
        pe_ratio = None

    pe_valid = pe_ratio is not None and pe_ratio <= FUNDAMENTAL_THRESHOLDS["P/E_MAX"]
    eps_growth_valid = fundamentals["EPS_GROWTH"] >= FUNDAMENTAL_THRESHOLDS["EPS_GROWTH_MIN"]
    rsi_valid = data['RSI'].iloc[-1] <= TECHNICAL_THRESHOLDS["RSI_MAX"]
    

    # Add reasons
    if pe_valid:
        reasons.append(f"P/E ratio ({pe_ratio}) is below {FUNDAMENTAL_THRESHOLDS['P/E_MAX']}.")
    if eps_growth_valid:
        reasons.append(f"EPS growth ({fundamentals['EPS_GROWTH'] * 100:.1f}%) is above {FUNDAMENTAL_THRESHOLDS['EPS_GROWTH_MIN'] * 100}%.")
    if rsi_valid:
        reasons.append(f"RSI ({data['RSI'].iloc[-1]:.1f}) indicates the stock is oversold.")

    if pe_valid and eps_growth_valid and rsi_valid:
        return {"ticker": ticker, "price": price, "reasons": reasons}
    return None


# Analyze stocks
def analyze_stocks_in_chunks(stock_list, chunk_size=50, delay=60):
    results = []
    for i in range(0, len(stock_list), chunk_size):
        chunk = stock_list[i:i + chunk_size]
        print(f"Processing chunk {i // chunk_size + 1}/{-(-len(stock_list) // chunk_size)}...")
        
        # Analyze the current chunk
        for ticker in chunk:
            print(f"Analyzing {ticker}...")
            screened_stock = screen_stock(ticker)
            if screened_stock:
                results.append(screened_stock)
        
        # Pause between chunks
        if i + chunk_size < len(stock_list):
            print(f"Waiting {delay} seconds before processing the next chunk...")
            time.sleep(delay)

    return results

# Run daily analysis
def run_daily_analysis():
    stock_list = get_nasdaq_stocks()
    if not stock_list:
        print("No stocks to analyze.")
        return

    # Analyze in chunks (50 stocks at a time, with a 1-minute delay)
    results = analyze_stocks_in_chunks(stock_list, chunk_size=50, delay=30)

    today = dt.date.today().strftime("%Y-%m-%d")
    output_file = f"stock_recommendations_{today}.txt"

    with open(output_file, "w") as f:
        if results:
            f.write("Buy:\n")
            for stock in results:
                f.write(f"- {stock['ticker']} ({stock['price']:.2f})\n")  # Include price here
                for reason in stock["reasons"]:
                    f.write(f"  * {reason}\n")
        else:
            f.write("No stocks meet the buy criteria today.\n")

    print(f"Analysis complete. Results saved to {output_file}.")


# Schedule
schedule.every().monday.at("09:00").do(run_daily_analysis)
schedule.every().tuesday.at("09:00").do(run_daily_analysis)
schedule.every().wednesday.at("09:00").do(run_daily_analysis)
schedule.every().thursday.at("09:00").do(run_daily_analysis)
schedule.every().friday.at("09:00").do(run_daily_analysis)

# Run immediately
run_daily_analysis()
print("Stock Analyzer running. Press Ctrl+C to exit.")
while True:
    schedule.run_pending()
    time.sleep(1)
