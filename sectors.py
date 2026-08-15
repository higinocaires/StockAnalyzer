"""Normalize Yahoo / GICS sector labels into peer groups."""

SECTOR_ALIASES = {
    "technology": "Information Technology",
    "information technology": "Information Technology",
    "healthcare": "Health Care",
    "health care": "Health Care",
    "financial": "Financials",
    "financials": "Financials",
    "real estate": "Real Estate",
    "communication services": "Communication Services",
    "communications": "Communication Services",
    "communication": "Communication Services",
    "consumer discretionary": "Consumer Discretionary",
    "consumer staples": "Consumer Staples",
    "industrials": "Industrials",
    "industrial": "Industrials",
    "materials": "Materials",
    "energy": "Energy",
    "utilities": "Utilities",
    "unknown": "Unknown",
}

# Trailing P/E is a weak value metric for these groups.
WEAK_VALUE_SECTORS = frozenset({"Financials", "Real Estate"})

THRESHOLD_SECTORS = {
    "Information Technology": "Technology",
    "Health Care": "Healthcare",
    "Utilities": "Utilities",
}


def canonical_sector(sector):
    """Map a raw sector string to a GICS-style peer group name."""
    if sector is None:
        return "Unknown"
    text = str(sector).strip()
    if not text or text.lower() == "nan":
        return "Unknown"
    return SECTOR_ALIASES.get(text.lower(), text)
