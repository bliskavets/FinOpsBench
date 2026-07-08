"""tools_augmented.py – Toolbox for the *augmented* synthetic finance DB
-----------------------------------------------------------------------
This module offers a collection of small, single-responsibility functions that
an LLM agent can invoke to retrieve information from, or perform calculations
upon, the `synthetic_finance.db` database created by
`synthetic_db_generator_augmented.py`.

The design purposefully breaks tasks into multiple hops so that solving the
sample query – *percentage change in the allowance for loan losses (beginning
of year) from 2008 to 2009* – requires chaining several calls:

1. Discover the exact metric name (the agent might start with
   `list_metrics_containing('allowance for loan losses')`).
2. Translate the metric name into its internal `metric_id` via
   `get_metric_id()`.
3. Fetch the numeric values for the two years with
   `get_metric_value(year, metric_id)`.
4. Compute the percentage delta using `percentage_change()`.

Numerous **distractor** helpers are provided as well; they return perfectly
valid data but are *irrelevant* to the target question.  These are intended to
increase the reasoning depth required from the agent.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"

def _get_conn():
    """Create a *new* SQLite connection to the finance DB (foreign-keys ON)."""
    conn = sqlite3.connect(_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

# ===========================================================================
#  Discovery helpers (may return multiple rows – used for *searching*)
# ===========================================================================

def list_metrics_containing(keyword: str) -> List[str]:
    """Return all metric names that include the *keyword* (case-insensitive)."""
    kw_like = f"%{keyword.lower()}%"
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT name FROM metrics WHERE lower(name) LIKE ? ORDER BY name""",
            (kw_like,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]

# ===========================================================================
#  ID ↔ name mapping tools
# ===========================================================================

def get_metric_id(metric_name: str) -> int:
    """Return the unique *metric_id* corresponding to *metric_name*.

    Raises
    ------
    ValueError if the metric cannot be found (exact match, case-insensitive).
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT metric_id FROM metrics WHERE lower(name) = lower(?)",
            (metric_name,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in catalogue.")
    return row[0]


def get_metric_name(metric_id: int) -> str:
    """Inverse of *get_metric_id*: retrieve human-readable name by id."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM metrics WHERE metric_id = ?",
            (metric_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric id {metric_id} not found.")
    return row[0]

# ===========================================================================
#  Numeric data retrieval
# ===========================================================================

def get_metric_value(year: int, metric_id: int) -> int:
    """Return *amount_millions* for the given (year, metric_id) tuple."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT amount_millions
               FROM yearly_financials
               WHERE year = ? AND metric_id = ?""",
            (year, metric_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data for metric_id={metric_id} in year={year}.")
    return row[0]

# ===========================================================================
#  Basic arithmetic helpers
# ===========================================================================

def percentage_change(old_value: int | float, new_value: int | float) -> str:
    """Compute percent change from *old_value* → *new_value* (rounded, with '%')."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    pct = (new_value - old_value) / old_value * 100
    pct_round = int(round(pct))
    return f"{pct_round}%"


def absolute_change(old_value: int | float, new_value: int | float) -> int:
    """Return the raw arithmetic difference (new − old). Useful but *distractor*."""
    return new_value - old_value

# ===========================================================================
#  Convenience wrappers (mostly *distractors*)
# ===========================================================================

def get_random_metric_value(year: int) -> Tuple[str, int]:
    """Pick *any* random metric for the specified year and return (name, value)."""
    import random
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_id, amount_millions FROM yearly_financials WHERE year = ?", (year,))
        rows = cur.fetchall()
    if not rows:
        raise ValueError(f"No metrics stored for year {year}.")
    metric_id, val = random.choice(rows)
    return get_metric_name(metric_id), val


def list_years_available() -> List[int]:
    """Return ascending list of all fiscal years present in the database."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM yearly_financials ORDER BY year")
        years = [r[0] for r in cur.fetchall()]
    return years

# Note to future users: additional helpers can be added below as needed.
