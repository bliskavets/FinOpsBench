"""Tools for interacting with the synthetic LKQ-rental-expense database.

All functions below are meant to be invoked by an autonomous agent.  They are
therefore intentionally *narrow*: each exposes one small, easily-described
capability rather than a wide SQL surface area.

Guiding principles
------------------
1.  No raw SQL access – the agent must compose higher-level abstractions.
2.  Multi-hop retrieval – the agent will need to call at least **two** tools
    (one per year) plus a computation helper in order to reach the final
    answer.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Helper – internal only (not to be exposed as a tool)
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetch_one(sql: str, params: Tuple) -> float:
    """Run a SQL query that returns a single row / single scalar value."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s – %s" % (sql, params))
        return row[0]
    finally:
        conn.close()

###############################################################################
# Public tools (visible to the agent)
###############################################################################

def list_years_with_rental_expense() -> List[int]:
    """Return ascending list of fiscal years for which rental-expense figures are stored."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM rental_expense ORDER BY year ASC;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_rental_expense(year: int) -> float:
    """Retrieve the rental expense for *year* (in millions of USD).

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2007).
    Returns
    -------
    float
        Expense amount rounded to one decimal place (millions).
    """
    value = _fetch_one(
        "SELECT amount_millions FROM rental_expense WHERE year = ?;",
        (year,),
    )
    # Store/return with one-decimal precision just like the original narrative.
    return round(value, 1)


def compute_percentage_change(old_value: float, new_value: float, *, as_string: bool = False):
    """Compute percentage change from *old_value* → *new_value*.

    Equivalent to `(new − old) / old × 100`.

    If *as_string* is ``True``, the result is rounded to the nearest whole
    percent and returned as a string with a trailing percent sign (e.g.
    "47%"), matching common wording in 10-K disclosures.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of 0.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct)}%" if as_string else pct
