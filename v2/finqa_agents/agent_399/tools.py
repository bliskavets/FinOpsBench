"""tools.py
A collection of high-level helper functions ("tools") that the agent can call
in order to reason about the dividend information contained in the synthetic
SQLite database generated in step-2.

The agent NEVER interacts with the SQL layer directly – each tool hides the
SQL details and exposes a human-readable function name plus docstring that
describes its purpose.

Available tools
---------------
1. list_dividend_years()        -> list[int]
   Return every fiscal year for which a cash-dividend value is available.

2. get_dividend_amount(year)    -> float
   Given a specific fiscal year (e.g. 2010), return the cash dividend paid in
   that year (in millions of USD).

3. calculate_percentage_growth(old_value, new_value) -> float
   Pure utility function that calculates the percentage growth from an older
   numeric value to a newer one.
   Example: old_value = 56, new_value = 71  ==>  ((71-56)/56)*100 ≈ 26.79

These three tools are sufficient, yet require the agent to perform multiple
steps (≥2 hops) to obtain the final answer to the target question.
"""

from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _connect():
    """Return a *new* SQLite connection to the synthetic database."""
    return sqlite3.connect(_DB_PATH.as_posix())


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def list_dividend_years() -> List[int]:
    """List all fiscal years that have an associated cash-dividend record.

    Returns:
        A list of years (type int) sorted in ascending order, e.g. [2009, 2010, 2011].
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM dividends ORDER BY year ASC;")
        years = [row[0] for row in cur.fetchall()]
    return years


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_dividend_amount(year: int) -> float:
    """Retrieve the cash dividend (in millions of USD) for the specified year.

    Args:
        year: Fiscal year of interest, e.g. 2010.

    Returns:
        The cash dividend as a float.  If the year is not found, raises ValueError.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT cash_dividend_musd FROM dividends WHERE year=?;", (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No dividend information available for year {year}.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def calculate_percentage_growth(old_value: float, new_value: float) -> float:
    """Calculate the percentage growth from `old_value` to `new_value`.

    Formula: ((new_value - old_value) / old_value) * 100

    Args:
        old_value: Numeric value representing the earlier measurement.
        new_value: Numeric value representing the later measurement.

    Returns:
        The percentage growth as a float (not yet formatted as a string).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage growth.")
    return ((new_value - old_value) / old_value) * 100.0
