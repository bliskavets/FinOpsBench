""" 
Tool definitions for the synthetic RSU-fair-value environment (basic version).
Each tool is a plain Python function with a descriptive docstring so that a
language-model agent (e.g. via smolagents) can understand which tool to call
and for what purpose.

All tools hide the underlying SQL complexity – an agent cannot query the
database directly but must rely on these abstractions.  By splitting the task
into two tools (data retrieval and numeric calculation) we guarantee that the
correct solution requires at least two coordinated tool calls.
"""

import sqlite3
from typing import Optional, Tuple

DB_PATH = "synthetic_finance.db"  # default location used by generator

# ---------------------------------------------------------------------------
# Low-level helper (not exposed as a tool) -----------------------------------
# ---------------------------------------------------------------------------

def _fetch_fair_value(year: int) -> Optional[float]:
    """Internal helper to fetch the grant-date fair value per share for *year*."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT fair_value FROM grant_fair_values WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Public tools ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def get_grant_fair_value_per_share(year: int) -> float:
    """
   Return the grant-date fair value per share for the specified calendar *year*.
   If the year is not present in the database, the function raises a ValueError.
   Example usage:
        >>> get_grant_fair_value_per_share(2014)  # → 45.45
    """
    value = _fetch_fair_value(year)
    if value is None:
        raise ValueError(f"No fair-value record found for year {year}.")
    return value


def calculate_growth_rate(old_value: float, new_value: float, precision: int = 1) -> str:
    """
   Calculate the percentage growth from *old_value* to *new_value* and return it
   as a formatted string, rounded to *precision* decimal places and suffixed by
   a percent sign.  For example:
        >>> calculate_growth_rate(40.13, 45.45)
        '13.3%'
   The formula used is:  (new − old) / old × 100.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing growth rate.")
    rate = (new_value - old_value) / old_value * 100.0
    return f"{rate:.{precision}f}%"

# Expose list of tool callables (handy for agent wiring)
ALL_TOOLS: Tuple = (
    get_grant_fair_value_per_share,
    calculate_growth_rate,
)