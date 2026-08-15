"""Technical indicators computed from price history."""


def calculate_rsi(data, period=14):
    """
    Calculate the latest Relative Strength Index (RSI) for the given OHLC data.
    """
    delta = data["Close"].diff(1)
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(window=period).mean()
    avg_loss = loss.rolling(window=period).mean()
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.iloc[-1]
