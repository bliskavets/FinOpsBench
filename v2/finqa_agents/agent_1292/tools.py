import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Helper that executes a query expected to return a single integer value."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_metric_amount_for_year(metric: str, year: int) -> Optional[int]:
    """
    Retrieve the amount (in millions of dollars) for a given metric and calendar year.

    Parameters
    ----------
    metric : str
        Description of the financial metric (case-insensitive match).
    year : int
        Calendar year (e.g., 2008, 2009).

    Returns
    -------
    Optional[int]
        The amount expressed in millions of dollars, or ``None`` if no row exists.
    """
    query = (
        "SELECT amount_millions FROM mortgage_loans_summary "
        "WHERE LOWER(metric) = LOWER(?) AND year = ?"
    )
    return _fetch_single_value(query, (metric, year))


def calculate_change(value_new: int, value_old: int) -> int:
    """
    Calculate the change between two integer values (new minus old).

    This utility tool exists so that obtaining the final answer requires
    more than one tool invocation.  It performs a simple arithmetic
    subtraction and returns the result.
    """
    if value_new is None or value_old is None:
        raise ValueError("Both values must be provided to compute the change.")
    return value_new - value_old