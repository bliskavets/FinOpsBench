import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------
# DB-access helper (kept private – *not* exposed as a tool itself)
# ---------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Internal helper that runs a parameterised SELECT and returns a single value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows – check input parameters.")
    return row[0]

# ---------------------------
# Tools available to an agent
# ---------------------------

def get_retirement_contribution(year: int) -> int:
    """
    Return the company 401(k) contribution (in whole dollars) for the specified year.
    Example usage:
        >>> get_retirement_contribution(2002)
        979000
    """
    return int(_fetch_one(
        "SELECT contribution FROM retirement_contributions WHERE year = ?",
        (year,)
    ))

def list_available_contribution_years() -> List[int]:
    """
    Return a sorted list of all years for which 401(k) contribution data are stored.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM retirement_contributions ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years

def calculate_percentage_change(old_value: int, new_value: int) -> float:
    """
    Compute the percentage change from old_value to new_value (i.e. (new-old)/old * 100).

    The result is returned as a Python float. The caller can format/round as desired.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0
