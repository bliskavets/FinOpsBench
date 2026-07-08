import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # the database file created by synthetic_db_generator.py


def _get_connection():
    """Internal helper that opens a read-only connection to the sqlite database."""
    return sqlite3.connect(DB_PATH)


def get_adjustments_valuation_allowances(year: int) -> Optional[float]:
    """
    Retrieve the numerical value of the item "adjustments to valuation allowances" for the
    provided fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g. 2011, 2012).

    Returns
    -------
    Optional[float]
        The value for the given year or None if the record is absent.
    """
    query = (
        "SELECT value FROM income_tax_analysis "
        "WHERE year = ? AND LOWER(item) = LOWER(?) LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year, "adjustments to valuation allowances"))
        row = cur.fetchone()
        if row:
            return float(row[0])
    return None


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """
    Compute the percentage change from an old value to a new value.

    The formula is: ((new - old) / old) * 100

    Parameters
    ----------
    old_value : float
        The starting value.
    new_value : float
        The ending value.

    Returns
    -------
    float
        The percentage change, positive for an increase, negative for a decrease.
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percentage change")
    return ((new_value - old_value) / old_value) * 100.0