import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

###########################
#   Database Access Layer #
###########################

def _fetch_one(query: str, params: tuple):
    """Helper that opens a short-lived connection, executes the query and
    returns a single value.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s" % query)
        return row[0]

###########################
#          TOOLS          #
###########################

def list_available_years() -> List[int]:
    """Return a sorted list of years for which net derivative liability data is stored."""
    query = "SELECT year FROM derivative_liabilities ORDER BY year ASC"
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        rows = cur.execute(query).fetchall()
    return [r[0] for r in rows]


def get_net_derivative_liabilities(year: int) -> int:
    """Return the *net derivative liabilities under bilateral agreements* for the
    specified year (in millions)."""
    return int(_fetch_one(
        "SELECT net_derivative_liabilities_millions FROM derivative_liabilities WHERE year = ?",
        (year,)
    ))


def calculate_change(later_year_value: int, earlier_year_value: int) -> int:
    """Return the change (increase/decrease) between two yearly values.

    The result is: later_year_value minus earlier_year_value.
    """
    return later_year_value - earlier_year_value
