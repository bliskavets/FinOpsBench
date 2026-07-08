import sqlite3
import os
from typing import List, Optional

###############################################################################
# Helper utilities (internal, not intended to be used by an agent directly)  #
###############################################################################

_DB_PATH_ENV = "SYNTHETIC_FINANCE_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_db_path() -> str:
    """Return the path to the SQLite database. The environment variable
    `SYNTHETIC_FINANCE_DB_PATH` can be used to override the location so that
    the same code works in both the basic and augmented environments.
    """
    return os.environ.get(_DB_PATH_ENV, _DEFAULT_DB_PATH)


def _fetch_one(query: str, params: tuple) -> Optional[int]:
    """Internal convenience wrapper around a SELECT that returns a single
    integer value (or None if no row is found)."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to perform a SELECT that returns multiple rows."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
#                   Public tools available to the agent                      #
###############################################################################


def list_years_for_category(category: str) -> List[int]:
    """Return a sorted list of years for which we have data for the specified
    investing & lending category.

    Example:
        list_years_for_category("debt securities and loans")  -> [2013, 2014, 2015]
    """
    rows = _fetch_all(
        """SELECT year FROM investing_lending_results
           WHERE category = ? ORDER BY year ASC""",
        (category.lower(),),
    )
    return [r[0] for r in rows]


def get_debt_securities_and_loans_amount(year: int) -> Optional[int]:
    """Return the amount (in millions of USD) recorded for the line item
    "debt securities and loans" in the specified year.

    Args:
        year (int): Year of interest (e.g., 2015).

    Returns:
        int | None: The amount in millions if available, else None.
    """
    amount = _fetch_one(
        """SELECT amount_millions FROM investing_lending_results
           WHERE category = 'debt securities and loans' AND year = ?""",
        (year,),
    )
    return amount


def get_max_value(numbers: List[int]) -> Optional[int]:
    """Utility tool that returns the maximum value from a list of integers.
    Provided so the agent can off-load the comparison step to a callable
    instead of performing the logic in its own reasoning chain.
    """
    if not numbers:
        return None
    return max(numbers)
