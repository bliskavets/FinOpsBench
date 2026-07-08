import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _query_single_value(sql: str, params: tuple) -> float:
    """Internal helper to fetch a single float value from the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in database")
    return float(row[0])


def get_year_end_shares(year: int) -> float:
    """
    Return the number of shares outstanding (in millions) for December 31 of the
    requested calendar year.
    """
    iso_date = f"{year}-12-31"
    sql = "SELECT shares_outstanding FROM share_balances WHERE date = ?"
    return _query_single_value(sql, (iso_date,))


def calculate_average(values: List[float]) -> float:
    """Return the arithmetic mean of the provided numbers."""
    if not values:
        raise ValueError("Values list is empty")
    return sum(values) / len(values)
