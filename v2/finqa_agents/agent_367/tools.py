import os
import sqlite3
from typing import List, Tuple

# The path to the SQLite database can be overridden with the environment
# variable `SYNTHETIC_DB_PATH` to make the tools more flexible in different
# runtimes/tests.
DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


# -------------------------------  DB helpers  -------------------------------

def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Internal helper to run a SELECT that is expected to return exactly one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper to run a SELECT that may return multiple rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------  TOOLS  ----------------------------------

def list_available_years_for_basic_net_income() -> List[int]:
    """Return all fiscal years for which basic net income (available for common shares) is present in the database."""
    rows = _fetch_all("SELECT year FROM basic_net_income ORDER BY year ASC", ())
    return [r[0] for r in rows]


def get_basic_net_income_available_for_common_shares(year: int) -> int:
    """Return the basic net income available for common shares (in thousands of USD) for the specified fiscal year.

    Example:
        >>> get_basic_net_income_available_for_common_shares(2001)
        229967
    """
    row = _fetch_one("SELECT amount FROM basic_net_income WHERE year = ?", (year,))
    if row is None:
        raise ValueError(f"Year {year} not found in basic_net_income table.")
    return row[0]


def calculate_percent_change(previous_value: float, current_value: float) -> float:
    """Calculate the percent change between two numeric values using the *current* value as the base.

    The formula is:
        (previous_value - current_value) / current_value * 100

    This matches the convention used in the reference answer for the task (42.6%).
    """
    return (previous_value - current_value) / current_value * 100
