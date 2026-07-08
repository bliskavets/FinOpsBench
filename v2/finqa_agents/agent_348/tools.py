import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

def _get_connection(db_path: Optional[str] = None):
    """Internal helper to get a SQLite connection (read-only)."""
    path = db_path or DB_PATH
    return sqlite3.connect(path)

def get_net_revenue_for_year(year: int, db_path: Optional[str] = None) -> float:
    """Return the net revenue (in millions) for the specified `year`.

    Parameters
    ----------
    year : int
        The fiscal year whose net revenue should be fetched.
    db_path : str, optional
        Override the default database path if needed.

    Returns
    -------
    float
        The net revenue amount (in millions of dollars).
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM financial_data
        WHERE year = ? AND metric = 'net_revenue'
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Net revenue for year {year} not found in the database.")
    return float(row[0])

def calculate_percentage_change(start_amount: float, end_amount: float) -> float:
    """Compute the absolute percentage change from `start_amount` to `end_amount`.

    The result is returned as a floating-point percentage (e.g., 15.1 for 15.1%).
    """
    if start_amount == 0:
        raise ZeroDivisionError("Start amount cannot be zero when computing percentage change.")
    return abs(end_amount - start_amount) / start_amount * 100
