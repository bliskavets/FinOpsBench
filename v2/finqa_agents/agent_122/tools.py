import sqlite3
from typing import Optional

DB_PATH_DEFAULT = "synthetic_finance.db"

# ----------------------- Database helpers -----------------------

def _query_single_value(query: str, params: tuple, db_path: str) -> Optional[float]:
    """Internal helper to run a query that should return a single numeric value."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

# ---------------------------- TOOLS -----------------------------

def get_dividend_paid_total(year: int, db_path: str = DB_PATH_DEFAULT) -> Optional[float]:
    """
    Return the total cash dividend paid (in millions of USD) for the given fiscal year.
    Example usage: get_dividend_paid_total(2014) -> 170.0
    """
    query = "SELECT total_amount_millions FROM dividends WHERE year = ?;"
    return _query_single_value(query, (year,), db_path)


def get_dividend_paid_per_share(year: int, db_path: str = DB_PATH_DEFAULT) -> Optional[float]:
    """
    Return the cash dividend amount declared per share (USD) for the given fiscal year.
    Example usage: get_dividend_paid_per_share(2014) -> 1.10
    """
    query = "SELECT amount_per_share FROM dividends WHERE year = ?;"
    return _query_single_value(query, (year,), db_path)


def list_dividend_years(db_path: str = DB_PATH_DEFAULT) -> list:
    """
    Return a list of fiscal years for which dividend data is available in the database.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year FROM dividends ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
