"""Tools module providing high-level helper functions ("tools") that an agent can invoke
in order to retrieve data from the synthetic_finance.db database and perform
simple calculations.  Direct SQL access is hidden – each tool performs a
specific, self-contained task that could be combined with other tools to derive
answers.

The set of tools has been purposefully designed so that answering the target
question requires at least two hops:
  1. fetch the raw numbers for each relevant year, and
  2. calculate the percentage decline.

Every callable that is meant to be exposed to the agent is a top-level function
 with a clear natural-language docstring.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

def _get_connection():
    """Return a SQLite connection to the synthetic finance database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH}. Run synthetic_db_generator first."
        )
    return sqlite3.connect(str(_DB_PATH))


def _fetch_single_float(query: str, params: tuple) -> float:
    """Run a query that returns a single row / single float column."""
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("Requested data not found in database")
        return float(row[0])

###############################################################################
# Exposed tool functions
###############################################################################

def get_option_fair_value(year: int) -> float:
    """Return the weighted-average estimated fair value of stock options for a given year.

    Args:
        year: Four-digit integer (e.g., 2011).

    Returns:
        The weighted-average estimated fair value (float).
    """
    query = "SELECT weighted_avg_estimated_fair_value FROM option_fair_values WHERE year = ?;"
    return _fetch_single_float(query, (year,))


def list_years_available() -> List[int]:
    """Return a sorted list of years for which option fair value information exists."""
    query = "SELECT year FROM option_fair_values ORDER BY year;"
    with _get_connection() as conn:
        cur = conn.execute(query)
        return [int(r[0]) for r in cur.fetchall()]


def compute_percentage_decline(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute the percentage decline from old_value to new_value.

    Args:
        old_value: The earlier period's value (baseline).
        new_value: The later period's value.
        decimals: Number of decimal places to round to (default 1).

    Returns:
        A human-readable string like "10.8%".
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    decline = (old_value - new_value) / old_value * 100
    decline_rounded = round(decline, decimals)
    return f"{decline_rounded:.{decimals}f}%"


###############################################################################
# A convenience composite tool (still two hops if the agent prefers):
###############################################################################

def get_decline_between_years(year_start: int, year_end: int, decimals: int = 1) -> str:
    """Return the percentage decline in weighted-average estimated fair value between two years.

    This helper wraps get_option_fair_value and compute_percentage_decline, but an
    agent may choose to accomplish the task by calling the lower-level tools as
    separate steps.
    """
    old_val = get_option_fair_value(year_start)
    new_val = get_option_fair_value(year_end)
    return compute_percentage_decline(old_val, new_val, decimals)
