"""tools_augmented.py
------------------------------------------------
A richer set of helper tools that operate on the augmented synthetic
SQLite database created by `synthetic_db_generator_augmented.py`.

Design notes
------------
1.  The value required to answer the target question – "interest net of
    capitalized interest" – is *not* stored directly in the DB.  An
    agent must retrieve two component figures (interest expense and
    capitalized interest) and subtract them.
2.  To force multi-hop reasoning we avoid providing a single monolithic
    helper that returns the final net number.  Instead we expose atomic
    operations – querying raw values and performing arithmetic – that an
    agent has to chain together.
3.  A handful of additional, irrelevant helper functions are exposed to
    increase the action space and the chance of distraction.

Every public tool contains a short, human-readable docstring so a
language-model agent can infer its purpose.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Dict, List

###############################################################################
# Internal DB helpers (not exported)
###############################################################################

_DB_PATH: str = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the augmented database."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance DB not found at '{_DB_PATH}'. "
            "Run synthetic_db_generator_augmented.py first."
        )
    # `check_same_thread=False` so multiple threads (if any) can share.
    return sqlite3.connect(_DB_PATH, check_same_thread=False)

###############################################################################
# Core query-level tools
###############################################################################


def list_metric_names() -> List[str]:
    """Return an alphabetical list of all metric names stored in the DB."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT name FROM metrics ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_metric_category(metric_name: str) -> str:
    """Return the category of a given metric (e.g. 'expense', 'revenue')."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT category FROM metrics WHERE lower(name)=lower(?)", (metric_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in database.")
        return row[0]
    finally:
        conn.close()


def list_years_for_metric(metric_name: str) -> List[int]:
    """Return all years for which *metric_name* has data (ascending order)."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT year
            FROM yearly_metric_values AS y
            JOIN metrics             AS m ON m.metric_id = y.metric_id
            WHERE lower(m.name) = lower(?)
            ORDER BY year ASC
            """,
            (metric_name,),
        )
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_metric_value(metric_name: str, year: int) -> int:
    """Return the stored *thousands of dollars* value for *metric_name* in *year*."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT value
            FROM yearly_metric_values AS y
            JOIN metrics             AS m ON m.metric_id = y.metric_id
            WHERE lower(m.name)=lower(?) AND year=?
            """,
            (metric_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value found for metric '{metric_name}' in year {year}."
            )
        return int(row[0])
    finally:
        conn.close()

###############################################################################
# Arithmetic helper tools (pure Python, DB-agnostic)
###############################################################################


def calculate_difference(minuend: int | float, subtrahend: int | float) -> int | float:
    """Return *minuend − subtrahend* (useful for computing net metrics)."""
    return minuend - subtrahend


def calculate_percentage_change(old_value: int | float, new_value: int | float) -> str:
    """Return the percentage change from *old_value* to *new_value* formatted like 'X.X%'."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a zero baseline.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{pct:.1f}%"

###############################################################################
# Utility / distractor tools – not directly required but visible to the agent
###############################################################################


def sum_metric_across_years(metric_name: str) -> int:
    """Return the total of *metric_name* across all available years (distractor)."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT SUM(value)
            FROM yearly_metric_values AS y
            JOIN metrics             AS m ON m.metric_id = y.metric_id
            WHERE lower(m.name) = lower(?)
            """,
            (metric_name,),
        )
        (total,) = cur.fetchone()
        return int(total or 0)
    finally:
        conn.close()


###############################################################################
# Public export list – only names here are visible to the agent
###############################################################################

__all__ = [
    # Core look-up tools
    "list_metric_names",
    "get_metric_category",
    "list_years_for_metric",
    "get_metric_value",
    # Arithmetic helpers
    "calculate_difference",
    "calculate_percentage_change",
    # Misc / distractors
    "sum_metric_across_years",
]
