import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default path; the testing harness may override via argument


def _fetch_single_value(query: str, params: tuple = (), db_path: Optional[str] = None):
    """Utility: execute query expecting a single-row/single-column result and return that value."""
    path = db_path or _DB_PATH
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------
#                 PUBLIC TOOL FUNCTIONS
# ---------------------------------------------------


def get_net_revenue_amount(year: int, db_path: Optional[str] = None) -> float:
    """
    Retrieve the company net revenue for a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2016, 2017).
    db_path : str, optional
        Path to the SQLite database.  If omitted, the default synthetic
        database path is used.

    Returns
    -------
    float
        Net revenue expressed in millions of USD.
    """
    query = "SELECT amount_millions FROM net_revenue WHERE year = ?;"
    amount = _fetch_single_value(query, (year,), db_path)
    return float(amount)


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """
    Compute the percentage change from an old numeric value to a new one.

    The formula used is: ((new - old) / old) * 100.

    Parameters
    ----------
    old_value : float
        The baseline value.
    new_value : float
        The comparison value.

    Returns
    -------
    float
        The percentage change (positive for an increase, negative for a decrease).
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0
