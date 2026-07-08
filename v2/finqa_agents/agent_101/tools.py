import sqlite3
import os
from typing import List

"""
This module exposes high-level helper functions ("tools") that an agent can
invoke to ultimately compute the required growth rate in Aeronautics
operating profit.  The underlying SQLite database path can be supplied by the
environment variable `FINANCE_DB_PATH`; if the variable is not set the module
falls back to the default name `synthetic_finance.db` in the current working
folder.

Available tools
---------------
1. list_available_operating_profit_years() -> List[int]
   Return the list of years for which we have Aeronautics operating-profit
   figures.

2. get_aeronautics_operating_profit(year: int) -> float
   Fetch the operating-profit figure (in millions) for the specified year.

3. calculate_growth_rate(old_value: float, new_value: float) -> float
   Given two numeric values, compute the percentage growth from *old_value*
   to *new_value* (rounded to one decimal place).

The three functions are intentionally granular so that obtaining the final
answer requires several hops:
   • list years ➜ choose relevant two years (2010 & 2011)
   • fetch both profit numbers ➜ compute growth
"""

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _execute_scalar(query: str, params: tuple = ()):  # helper to fetch single value
    """Execute *query* that is expected to return a single row/column scalar."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows: %s %s" % (query, params))
    return row[0]

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_available_operating_profit_years() -> List[int]:
    """Return a sorted list of years that have operating-profit records."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM AeronauticsOperatingProfit ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_aeronautics_operating_profit(year: int) -> float:
    """Return the Aeronautics operating profit (in millions) for *year*."""
    value = _execute_scalar(
        "SELECT operating_profit FROM AeronauticsOperatingProfit WHERE year = ?;",
        (year,),
    )
    return float(value)


def calculate_growth_rate(old_value: float, new_value: float) -> float:
    """Calculate percentage growth from *old_value* to *new_value* (rounded to 1 d.p.)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute growth rate")
    return round((new_value - old_value) / old_value * 100, 1)


__all__ = [
    "list_available_operating_profit_years",
    "get_aeronautics_operating_profit",
    "calculate_growth_rate",
]