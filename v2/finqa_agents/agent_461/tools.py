"""tools.py

This module exposes high-level, task-oriented helper functions ("tools") that an
agent can call to reason about the pension-funding scenario without dealing
with raw SQL.  All interactions with the underlying SQLite database happen
inside these helpers, shielding the agent from implementation details.

Every tool contains a concise docstring that explains what the tool does and
what arguments it expects.  The tools purposely provide information in small,
composable chunks so that an agent must combine several of them (multi-hop
reasoning) to reach the final answer.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path(__file__).with_suffix("").parent / "synthetic_finance.db"

###############################################################################
# Low-level helpers (not meant to be exposed directly to the agent)           #
###############################################################################

def _execute_scalar(query: str, params: tuple = ()) -> float:
    """Execute a query that returns a single scalar (first column of first row)."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no data: %s – %s" % (query, params))
        return row[0]
    finally:
        conn.close()


def _execute_column(query: str, params: tuple = ()) -> List:
    """Return the first column of every row for the given query as a list."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()

###############################################################################
# Public tools                                                                #
###############################################################################

def list_contribution_years() -> List[int]:
    """Return a sorted list of all years for which plan-contribution data exist."""
    years = _execute_column("SELECT year FROM plan_contributions ORDER BY year;")
    return list(map(int, years))


def get_contribution_amount(year: int) -> float:
    """Return the cash contribution & benefit-payment amount (in USD millions) for the specified year."""
    amount = _execute_scalar(
        "SELECT amount FROM plan_contributions WHERE year = ?;", (year,)
    )
    return float(amount)


def compute_percentage_increase(new_value: float, old_value: float) -> float:
    """Compute the percentage increase from *old_value* to *new_value*, rounded to 2 decimal places."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage increase.")
    pct = ((new_value - old_value) / old_value) * 100.0
    return round(pct, 2)
