import os
import sqlite3
from typing import List

# Path to the synthetic database.  An environment variable can override the default
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_one(query: str, params: tuple):
    """Internal helper that executes a single-row SELECT and returns the first column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no results. Check input parameters.")
    return row[0]


# ---------------------------  Tools exposed to the agent  ---------------------------

def get_available_fiscal_years() -> List[int]:
    """
    Return a list of all fiscal years for which we have segment income data.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM financials ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_segment_income(year: int) -> float:
    """
    Fetch the segment income (in millions of dollars) for a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2018)

    Returns
    -------
    float
        Segment income for the requested year.
    """
    return float(_fetch_one("SELECT segment_income FROM financials WHERE year = ?;", (year,)))


def calculate_percentage_change(new_value: float, old_value: float, decimals: int = 1) -> float:
    """
    Calculate the percentage change from *old_value* to *new_value*.

    For example, if old_value=100 and new_value=120 the function returns 20.0.

    Parameters
    ----------
    new_value : float
        The newer (more recent) numeric value.
    old_value : float
        The older (baseline) numeric value.
    decimals : int, optional
        Number of decimal places to round the result to. Default is 1.

    Returns
    -------
    float
        Percentage change, rounded to the requested number of decimals.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero, cannot compute percentage change.")
    pct = (new_value - old_value) / old_value * 100
    return round(pct, decimals)
