import sqlite3
from typing import Dict

DB_PATH = "synthetic_finance.db"  # default path – test harness will generate the DB at this name

###############################
# Low-level helpers (private) #
###############################

def _fetch_single_value(query: str, params: tuple) -> float:
    """Execute a read-only SELECT that returns a single numeric cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("No data returned from the database for the given parameters.")
    return float(row[0])

########################
# Public tool helpers  #
########################

def get_identifiable_intangible_assets(company_name: str) -> float:
    """
    Return the amount (in U.S. dollars) allocated to identifiable intangible assets
    for the specified acquisition.
    """
    query = """
        SELECT identifiable_intangibles_usd
        FROM acquisitions
        WHERE company_name = ?
    """
    return _fetch_single_value(query, (company_name,))

def get_total_purchase_price(company_name: str) -> float:
    """
    Return the total purchase price consideration (in U.S. dollars) for the
    specified acquisition.
    """
    query = """
        SELECT total_purchase_price_usd
        FROM acquisitions
        WHERE company_name = ?
    """
    return _fetch_single_value(query, (company_name,))

def calculate_ratio(numerator: float, denominator: float) -> float:
    """
    Return the ratio (as a percentage) of `numerator` to `denominator`.
    The value is **not** rounded – callers can round as they see fit.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    return (numerator / denominator) * 100.0
