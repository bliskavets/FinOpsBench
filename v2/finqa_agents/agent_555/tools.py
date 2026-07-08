import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location created by the generator


def _fetch_percentage(key: str) -> int:
    """Internal helper – fetch an integer percentage stored under *key*.
    Raises KeyError if the key is absent so that calling agents can react.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT percent_value FROM percentages WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise KeyError(f"Percentage value for key '{key}' not found in the database.")
    return int(row[0])


# --------------------------- Public tool definitions ---------------------------

def get_unit_shipments_decrease() -> int:
    """Return the 2007 unit-shipments percentage decrease (versus 2006)."""
    return _fetch_percentage("unit_shipments_decrease")


def get_home_business_sales_increase() -> int:
    """Return the 2008 Home-Business net-sales percentage increase."""
    return _fetch_percentage("home_business_sales_increase")


def get_worldwide_handset_market_increase() -> int:
    """Return the worldwide handset-market shipments percentage increase figure."""
    return _fetch_percentage("worldwide_handset_market_increase")


def get_worldwide_market_share() -> int:
    """Return the segment's worldwide market-share percentage for 2007."""
    return _fetch_percentage("worldwide_market_share")


def combine_percentages(values: List[int]) -> int:
    """Utility tool that simply sums the provided integer percentages.
    The agent must call the individual *get_* tools first, gather their
    return values in a list and then feed that list to this combiner to
    obtain the consolidated percentage change between 2006 and 2008.
    """
    if not values:
        raise ValueError("No values supplied to combine_percentages().")
    if not all(isinstance(v, int) for v in values):
        raise TypeError("All elements supplied to combine_percentages() must be ints.")
    return sum(values)