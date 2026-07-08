"""
Tools for accessing synthetic finance database and performing calculations
"""
import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------- Helper (internal) -----------------------------

def _query_db(query: str, params: tuple = ()):  # internal helper, not exposed as a tool
    """Execute a read-only query against the SQLite database and return the result set."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -------------------------------  Tools  ------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return a sorted list of fiscal years for which valuation allowance data exists."""
    rows = _query_db(
        """
        SELECT DISTINCT year FROM valuation_allowances
        ORDER BY year
        """
    )
    return [row[0] for row in rows]


def get_balance_at_end_of_year(year: int) -> float:
    """Return the balance of deferred tax assets (valuation allowance) at the end of the given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2016, 2017, 2018)

    Returns
    -------
    float
        Balance at end of fiscal year, in millions of dollars.
    """
    rows = _query_db(
        """
        SELECT amount FROM valuation_allowances
        WHERE year = ? AND metric = 'balance_end'
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No balance_end data found for fiscal year {year}.")
    return rows[0][0]


def calculate_percentage_change(initial_value: float, final_value: float, decimals: int = 2) -> float:
    """Calculate the percentage change from initial_value to final_value.

    A positive result signifies growth, negative signifies decline.

    Parameters
    ----------
    initial_value : float
        Starting amount.
    final_value : float
        Ending amount.
    decimals : int, default 2
        Number of decimal places to round the percentage to.

    Returns
    -------
    float
        Percentage change rounded to the given decimals.
    """
    if initial_value == 0:
        raise ValueError("Cannot compute percentage change with an initial value of 0.")
    percent = (final_value - initial_value) / initial_value * 100
    return round(percent, decimals)

# Provide a list of public tool names (helps smol-agents introspection)
__all__ = [
    "list_available_fiscal_years",
    "get_balance_at_end_of_year",
    "calculate_percentage_change",
]