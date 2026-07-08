import os
import sqlite3
from typing import List, Optional

# -----------------------------------------------------------------------------
# Tools for interacting with the synthetic finance database (non-augmented).
# -----------------------------------------------------------------------------
# Every tool is a small, narrowly-scoped helper that hides SQL details from the
# agent.  Each tool opens the SQLite database, performs its query, returns the
# result in native Python types, and closes the connection immediately.  The
# default path of the database is `synthetic_finance.db`, but a different path
# can be supplied through the optional `db_path` argument if needed.
# -----------------------------------------------------------------------------

_DB_DEFAULT_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Internal helper: open a read-only connection to the SQLite database."""
    path = db_path or _DB_DEFAULT_PATH
    # `uri=True` + immutable flag prevents accidental writes during tool calls.
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# Public tool functions
# -----------------------------------------------------------------------------

def list_available_debt_maturity_years(db_path: Optional[str] = None) -> List[int]:
    """
    Return a list of all calendar years for which the database stores long-term
    debt maturity amounts.  The years are returned as Python integers and are
    **not** guaranteed to be sorted.

    Example
    -------
    >>> list_available_debt_maturity_years()
    [2011, 2009, 2010, 2012, 2013]
    """
    conn = _connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT year FROM debt_maturities")
        rows = cursor.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def get_debt_maturity_amount(year: int, db_path: Optional[str] = None) -> int:
    """
    Given a calendar year, return the amount of long-term debt (in thousands of
    dollars) that is scheduled to mature in that year.

    Parameters
    ----------
    year : int
        The calendar year to look up, e.g., 2011.

    Returns
    -------
    int
        The maturity amount expressed in thousands of dollars.

    Raises
    ------
    KeyError
        If the requested year is not present in the database.
    """
    conn = _connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT amount FROM debt_maturities WHERE year = ?", (year,))
        row = cursor.fetchone()
        if row is None:
            raise KeyError(f"No maturity information for year {year} in database")
        return row[0]
    finally:
        conn.close()