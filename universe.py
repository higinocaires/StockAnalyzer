"""Investable-universe rules: size, liquidity, and instrument type."""

from fundamentals import is_missing

MIN_PRICE = 5.0
MIN_MARKET_CAP = 500_000_000  # $500M
# Dollar volume (price × shares), not share count. $1M/day keeps quieter
# mid-caps (personal-account "good deals") without slipping into illiquid junk.
MIN_DOLLAR_VOLUME = 1_000_000

EXCLUDED_QUOTE_TYPES = frozenset(
    {
        "ETF",
        "MUTUALFUND",
        "INDEX",
        "OPTION",
        "FUTURE",
        "CURRENCY",
        "CRYPTOCURRENCY",
        "ECNQUOTE",
    }
)


def universe_rejection_reason(price, market_cap, average_volume, quote_type=None):
    """
    Return a skip reason if the name is not investable, otherwise None.

    Missing size or liquidity is a reject: we only keep names we can prove
    are large and liquid enough for a serious watchlist.
    """
    if quote_type:
        normalized_type = str(quote_type).upper()
        if normalized_type in EXCLUDED_QUOTE_TYPES:
            return f"quote type {quote_type}"

    if is_missing(price) or price < MIN_PRICE:
        return f"price {price} below ${MIN_PRICE:.2f}"

    if is_missing(market_cap) or market_cap < MIN_MARKET_CAP:
        return f"market cap {market_cap} below ${MIN_MARKET_CAP:,.0f}"

    if is_missing(average_volume):
        return "average volume missing"

    dollar_volume = price * average_volume
    if dollar_volume < MIN_DOLLAR_VOLUME:
        return f"dollar volume ${dollar_volume:,.0f} below ${MIN_DOLLAR_VOLUME:,.0f}"

    return None


def row_universe_rejection_reason(row):
    """Re-apply universe rules to a processed CSV row when the new columns exist."""
    if "Market Cap" not in row.index or "Avg Volume" not in row.index:
        return None

    quote_type = row["Quote Type"] if "Quote Type" in row.index else None
    return universe_rejection_reason(
        price=row.get("Price"),
        market_cap=row.get("Market Cap"),
        average_volume=row.get("Avg Volume"),
        quote_type=quote_type,
    )
