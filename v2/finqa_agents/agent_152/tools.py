import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# tools.py – minimal toolset to solve the MRRP ratio question (base version)
# -----------------------------------------------------------------------------
# The agent will not have direct SQL access.  Instead, it can call the Python
# functions defined below.  Each function hides the raw SQL and returns exactly
# the data item that is needed for the computation.
# -----------------------------------------------------------------------------

DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _query_single_value(sql: str, params: tuple):
    """Internal helper that executes the supplied SQL and returns a single value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for parameters " + str(params))
        return row[0]


# --------------------------------------------------------------------------
# Public tools (visible to the agent)
# --------------------------------------------------------------------------

def get_mrrp_obligation(year: int) -> float:
    """
    Return the MRRP obligation (in millions of USD) as of 31-Dec of the given
    calendar year.
    Example usage:
        >>> get_mrrp_obligation(2012)
        22.7
    """
    sql = "SELECT obligation FROM mrrp_financials WHERE year = ?;"
    return _query_single_value(sql, (year,))


def get_mrrp_assets(year: int) -> float:
    """
    Return the fair-value assets (in millions of USD) allocated to the MRRP as
    of 31-Dec of the given calendar year.
    Example usage:
        >>> get_mrrp_assets(2012)
        18.4
    """
    sql = "SELECT assets FROM mrrp_financials WHERE year = ?;"
    return _query_single_value(sql, (year,))
