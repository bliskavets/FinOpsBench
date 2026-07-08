"""tools.py

A small collection of task-oriented helpers that sit **on top** of the SQLite
finance database.  These helpers intentionally abstract away raw SQL so an
LLM-agent can reason about the domain instead of the underlying storage
syntax.

Only the functionality required to answer the question
    "what percentage of restricted stock was canceled in 2013?"
is exposed at this stage.  The correct solution path requires combining the
outputs of *at least* two tools – first retrieve the raw figures for 2013 and
then derive the percentage.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

_DEFAULT_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Low-level helper (not exported)                                             #
###############################################################################

def _fetch_single_value(query: str, params: tuple, db_path: Union[str, Path] = _DEFAULT_DB_PATH):
    """Utility: run *one* parameterised query and return the single value."""
    db_path = Path(db_path)
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError("No data returned for query")
        return row[0]

###############################################################################
# Public tools exposed to the agent                                           #
###############################################################################

def get_beginning_balance(year: int, db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> int:
    """Return the balance of restricted stock at the *beginning* of the given year.

    Example usage:
        >>> get_beginning_balance(2013)
        2804901
    """
    query = "SELECT balance_begin FROM restricted_stock_stats WHERE year = ?;"
    return _fetch_single_value(query, (year,), db_path)


def get_cancelled_units(year: int, db_path: Union[str, Path] = _DEFAULT_DB_PATH) -> int:
    """Return the number of restricted stock units that were cancelled in `year`."""
    query = "SELECT cancelled FROM restricted_stock_stats WHERE year = ?;"
    return _fetch_single_value(query, (year,), db_path)


def calculate_percentage(part: int, whole: int, precision: int = 2) -> str:
    """Compute `part / whole` expressed as a percentage.

    The result is formatted with `precision` decimal places and a trailing '%'.
    This is deliberately separated into its own tool so that an agent must
    combine multiple tool calls to reach the final answer.
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage.")
    percentage = (part / whole) * 100
    format_str = "{:." + str(precision) + "f}%"
    return format_str.format(percentage)


# The list of functions that will be visible to the agent when tools are
# imported using `from tools import *`.
__all__ = [
    "get_beginning_balance",
    "get_cancelled_units",
    "calculate_percentage",
]