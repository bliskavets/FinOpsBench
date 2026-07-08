import sqlite3
from typing import List

# Path to the SQLite database that synthetic_db_generator.py creates.
DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: tuple):
    """Internal helper to run a SELECT that should return a single row/column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    result = cur.fetchone()
    conn.close()
    return result[0] if result else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run a SELECT that may return many rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_available_years_for_category(category: str) -> List[int]:
    """
    Return a list of distinct years for which trading-revenue information exists
    for the specified category.  Years are returned in ascending order.
    Example usage:
        list_available_years_for_category("foreign exchange")  ->  [2012, 2013]
    """
    rows = _fetch_all(
        "SELECT DISTINCT year FROM trading_revenue WHERE category = ? ORDER BY year ASC",
        (category.lower(),),
    )
    return [row[0] for row in rows]


def get_trading_revenue(category: str, year: int) -> float:
    """
    Retrieve the trading revenue (in millions of USD) for the given category and
    calendar year. If no entry exists, returns None.
    """
    amount = _fetch_one(
        "SELECT amount_million FROM trading_revenue WHERE category = ? AND year = ?",
        (category.lower(), year),
    )
    return amount


def compute_average(values: List[float]) -> float:
    """
    Compute the arithmetic mean of a list of numeric values. If the list is
    empty, returns None.
    """
    if not values:
        return None
    return sum(values) / len(values)
