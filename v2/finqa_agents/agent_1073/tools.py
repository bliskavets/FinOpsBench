import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ------------------------- Low-level data access helpers -------------------------

def _query_single_value(query: str, params: tuple) -> Union[int, float]:
    """Internal helper to fetch a single scalar value from the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]

# ------------------------------ Public  Tools -----------------------------------

def get_intersegment_sales(year: int) -> float:
    """
    Return the amount of intersegment sales for the given year (in millions of U.S. dollars).
    Example usage:
        >>> get_intersegment_sales(2014)
        1941.0
    """
    query = "SELECT intersegment_sales FROM alumina_sales WHERE year = ?;"
    return float(_query_single_value(query, (year,)))


def get_total_sales(year: int) -> float:
    """
    Return the amount of total sales for the given year (in millions of U.S. dollars).
    Example usage:
        >>> get_total_sales(2014)
        5450.0
    """
    query = "SELECT total_sales FROM alumina_sales WHERE year = ?;"
    return float(_query_single_value(query, (year,)))


def compute_intersegment_share(year: int) -> float:
    """
    Calculate the percentage share (0-100) of intersegment sales relative to total sales
    for the specified year.
    This leverages the two primitive tools above and returns the share rounded to 4 decimals.

    Example:
        >>> compute_intersegment_share(2013)
        40.1657
    """
    intersegment = get_intersegment_sales(year)
    total = get_total_sales(year)
    if total == 0:
        raise ZeroDivisionError("Total sales is zero; cannot compute percentage share.")
    return round(intersegment / total * 100, 4)
