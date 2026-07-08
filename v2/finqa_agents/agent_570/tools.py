import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

def _fetch_one(query: str, params: tuple):
    """Internal helper to fetch a single row from the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------
# Publicly exposed tools
# ---------------------------

def get_annual_net_revenue(year: int) -> int:
    """
    Return the net revenue (in millions) for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which net revenue is requested (e.g., 2009, 2010).

    Returns
    -------
    int
        Net revenue amount expressed in millions of dollars.
    """
    query = "SELECT net_revenue_millions FROM annual_net_revenue WHERE year = ?;"
    return _fetch_one(query, (year,))

def list_years_with_revenue() -> List[int]:
    """
    List all fiscal years that have recorded net revenue figures in the database.

    Returns
    -------
    List[int]
        A list of years (ints) sorted in ascending order.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM annual_net_revenue ORDER BY year ASC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years

def calculate_difference(newer_amount: int, older_amount: int) -> int:
    """
    Compute the net change between two revenue amounts.

    Parameters
    ----------
    newer_amount : int
        The more recent (later year) revenue amount in millions.
    older_amount : int
        The earlier year revenue amount in millions.

    Returns
    -------
    int
        The difference (newer_amount - older_amount) in millions.
    """
    return newer_amount - older_amount
