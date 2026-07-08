import sqlite3
from typing import List

"""
A toolbox of small, focused helpers that an autonomous agent can combine in
order to derive insights from the synthetic finance database.  NONE of the
functions exposes raw SQL access – each returns a clean Python object so that
higher-level reasoning has to be performed by the caller.

All functions assume the database created by `synthetic_db_generator.py`
resides at the default path `synthetic_finance.db` (in the current working
directory).  If the file is relocated the agent should first move it back or
adapt the constant defined below.
"""

DB_PATH: str = "synthetic_finance.db"


def _query_single_value(query: str, params: tuple) -> float:
    """Internal helper that executes a scalar SQL query and returns the result."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    result = cur.fetchone()
    conn.close()
    if result is None:
        raise ValueError("No data returned for parameters %s" % (params,))
    return result[0]


def list_available_regions() -> List[str]:
    """Return a list with the distinct region names present in the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT region FROM defined_contribution_plan_expenses ORDER BY region"
    )
    regions = [row[0] for row in cur.fetchall()]
    conn.close()
    return regions


def list_years_for_region(region: str) -> List[int]:
    """Return the full set of years for which a given region has expense data."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year
        FROM defined_contribution_plan_expenses
        WHERE region = ?
        ORDER BY year
        """,
        (region,),
    )
    yrs = [row[0] for row in cur.fetchall()]
    conn.close()
    return yrs


def get_expense_for_region_and_year(region: str, year: int) -> float:
    """Obtain the numeric expense figure for a particular (region, year) pair."""
    return _query_single_value(
        """
        SELECT expense
        FROM defined_contribution_plan_expenses
        WHERE region = ? AND year = ?
        """,
        (region, year),
    )


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of a list of numeric values."""
    if not values:
        raise ValueError("Cannot compute average of an empty list")
    return sum(values) / len(values)


__all__ = [
    "list_available_regions",
    "list_years_for_region",
    "get_expense_for_region_and_year",
    "compute_average",
]