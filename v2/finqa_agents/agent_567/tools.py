import os
import sqlite3
from typing import List, Optional

"""
 tools.py

 A small collection of domain-specific helper functions that wrap the underlying
 SQLite database (``synthetic_finance.db``).  The agent does NOT have direct SQL
 access – every interaction with the datastore must go through one of the tools
 defined below.

 Only a subset of the tools is actually required to answer the target question
 (the percentage of short-term debt to total debt in 2019).  A few auxiliary
 tools are provided to make the environment richer and to give the agent a wider
 action space.
"""

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

_DB_FILE = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _run_query(sql: str, params: Optional[tuple] = None):
    """Utility to run a read-only query against the local SQLite database."""
    if params is None:
        params = ()
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_debt_categories(year: int) -> List[str]:
    """Return a list of all debt categories that exist for *year*.

    Example: ``list_debt_categories(2019)`` →
        ["short-term borrowings", "current portion of long-term debt", ...]
    """
    rows = _run_query(
        "SELECT DISTINCT category FROM debt_summary WHERE year = ? ORDER BY category;",
        (year,),
    )
    return [r[0] for r in rows]


def get_debt_amount(year: int, category: str) -> float:
    """Fetch the numeric *amount* (in millions USD) for a given *category* and *year*.

    The function raises ``ValueError`` if the pair (year, category) does not
    exist in the database.
    """
    rows = _run_query(
        "SELECT amount FROM debt_summary WHERE year = ? AND category = ?;",
        (year, category),
    )
    if not rows:
        raise ValueError(f"No data for year={year}, category='{category}'.")
    # Expect exactly one row
    return float(rows[0][0])


def get_short_term_borrowings(year: int) -> float:
    """Convenience wrapper around ``get_debt_amount`` for the category
    "short-term borrowings"."""
    return get_debt_amount(year, "short-term borrowings")


def get_total_debt(year: int) -> float:
    """Convenience wrapper that returns the *total debt* for the specified year."""
    return get_debt_amount(year, "total debt")

# ---------------------------------------------------------------------------
# A couple of auxiliary / potentially distracting tools
# ---------------------------------------------------------------------------

def get_long_term_debt(year: int) -> float:
    """Return the amount classified as *long-term debt* for *year*.  Not needed
    for the current question, but possibly useful in a broader analysis."""
    return get_debt_amount(year, "long-term debt")


def get_average_interest_rate_of_short_term_borrowings(year: int) -> float:
    """Provide the weighted-average interest rate (%) of short-term borrowings for
    the given year.  These numbers are hard-coded because they are mentioned in
    the scenario text but are not stored in the SQL database.
    """
    _interest_rates = {
        2019: 3.7,
        2018: 5.0,
    }
    if year not in _interest_rates:
        raise ValueError(f"Interest rate for year {year} unknown.")
    return _interest_rates[year]

# A list of the symbols that will be exposed when doing
# ``from tools import *``.  This is mainly for clarity.
__all__ = [
    "list_debt_categories",
    "get_debt_amount",
    "get_short_term_borrowings",
    "get_total_debt",
    "get_long_term_debt",
    "get_average_interest_rate_of_short_term_borrowings",
]
