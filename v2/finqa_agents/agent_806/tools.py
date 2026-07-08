"""tools.py

A collection of high-level helper functions ("tools") that an agent can call
in natural language.  The tools hide every detail of the underlying SQLite
schema and give the agent a clean, documented surface to work with.

Each tool is *stateless* – it opens a connection to the local synthetic
finance database, performs its query / computation, closes the connection and
returns the result.

The database file is expected to be created by `synthetic_db_generator.py` and
stored under the default name `synthetic_finance.db` in the working
directory.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Small internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------


def _fetch_single_value(sql: str, params: Tuple) -> float:
    """Execute a SQL query that should return a single numeric cell."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned from database for params " + str(params))
        return float(row[0])


# ---------------------------------------------------------------------------
# TOOLS (these are meant to be used by the agent)
# ---------------------------------------------------------------------------


def get_severance_expense(year: int) -> float:
    """Return the recognised expense (in $ millions) for severance and other
    benefits in the given fiscal `year`.
    Example: `get_severance_expense(2015)` -> 207.7
    """
    sql = "SELECT expense FROM severance_expenses WHERE fiscal_year = ?;"
    return _fetch_single_value(sql, (year,))


def calculate_percentage_decrease(old_value: float, new_value: float) -> float:
    """Given an `old_value` and a `new_value`, calculate the percentage decrease
    from old to new, rounded to two decimals.  A positive result means the
    value went down.
    Example: (207.7, 33.9) -> 83.67
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    decrease = (old_value - new_value) / old_value * 100
    return round(decrease, 2)


# A convenience wrapper which still requires two hops (one DB + one math).
# It is intentionally *not* used in the reference plan so the agent has the
# option to try a shortcut – or to follow the explicit multi-step path.

def get_percentage_decrease_between_years(start_year: int, end_year: int) -> float:
    """Directly compute the percentage decrease in severance expense between two
    fiscal years.  This is a thin wrapper combining the other tools, provided
    mainly for completeness.
    """
    start_expense = get_severance_expense(start_year)
    end_expense = get_severance_expense(end_year)
    return calculate_percentage_decrease(start_expense, end_expense)
