import sqlite3
import os
from typing import Optional

# -----------------------------------------------------------------------------
# Helper / Internal utilities
# -----------------------------------------------------------------------------

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(_THIS_DIR, "synthetic_finance.db")


def _fetch_single_value(query: str, params: tuple, db_path: Optional[str] = None):
    """Internal helper that executes `query` (should return a single value)."""
    path = db_path or DEFAULT_DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{path}'. Make sure you have run"
            " `synthetic_db_generator.py` before using the tools."
        )

    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query parameters: %s" % (params,))
    return row[0]


# -----------------------------------------------------------------------------
# Public tool functions (these are the *Tools* exposed to an agent)
# -----------------------------------------------------------------------------

def get_valuation_allowance_decrease(year: int, db_path: Optional[str] = None) -> int:
    """
    Retrieve the *decrease in current-period tax positions* (valuation allowance
    changes table) for a given `year`.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2014)
    db_path : str, optional
        Path to the SQLite database.  If omitted, defaults to the synthetic
        finance DB located next to this file.

    Returns
    -------
    int
        The signed integer representing the decrease.  Negative numbers
        indicate a decrease (as per the source data).
    """
    query = "SELECT decrease FROM valuation_allowance_changes WHERE year = ?;"
    return int(_fetch_single_value(query, (year,), db_path))


def get_year_end_balance(year: int, db_path: Optional[str] = None) -> int:
    """
    Retrieve the *year-end balance* of the valuation allowance for the given
    `year`.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2014)
    db_path : str, optional
        Path to the SQLite database.  If omitted, defaults to the synthetic
        finance DB located next to this file.

    Returns
    -------
    int
        The year-end balance as a positive integer.
    """
    query = "SELECT end_balance FROM valuation_allowance_changes WHERE year = ?;"
    return int(_fetch_single_value(query, (year,), db_path))

# The list of objects that will be exported when using `from tools import *`
__all__ = [
    "get_valuation_allowance_decrease",
    "get_year_end_balance",
]