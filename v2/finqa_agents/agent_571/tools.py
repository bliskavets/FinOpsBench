"""tools.py – Abstractions on top of the synthetic finance database

These tools wrap all the SQL required to get the information that an agent
would need in order to answer questions about PMI exit-cost cash payments.
No raw SQL access is exposed to the agent – only clean, human-readable
functions with docstrings that describe their purpose.

All numbers are expressed in millions, exactly as stored in the database.
"""

import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (NOT exported)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params=()):
    """Execute a query that is expected to return a single row / single column."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Public tools – these will be visible to, and callable by, the agent.
# ---------------------------------------------------------------------------

__all__ = [
    "get_cash_payment_for_year",
    "get_years_with_cash_payment_between",
]


def get_cash_payment_for_year(year: int) -> int:
    """Return the cash payment related to exit costs for the given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2014)

    Returns
    -------
    int
        Cash payment in millions.  If the year is not present, returns None.
    """
    query = (
        "SELECT cash_payment_millions "
        "FROM exit_cost_cash_payments "
        "WHERE year = ?"
    )
    return _fetch_one(query, (year,))


def get_years_with_cash_payment_between(start_year: int, end_year: int) -> List[int]:
    """Return a sorted list of years for which cash-payment data exists.

    The range is inclusive: both *start_year* and *end_year* are considered.

    Examples
    --------
    >>> get_years_with_cash_payment_between(2013, 2015)
    [2013, 2014, 2015]
    """
    query = (
        "SELECT year "
        "FROM exit_cost_cash_payments "
        "WHERE year BETWEEN ? AND ? "
        "ORDER BY year"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, (start_year, end_year))
        rows = cur.fetchall()
    return [row[0] for row in rows]
