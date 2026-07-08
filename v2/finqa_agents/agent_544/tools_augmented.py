"""tools_augmented.py

High-level, human-readable helper functions that expose only the **necessary** 
operations an external agent should be allowed to execute against the augmented
`synthetic_finance.db` created in step-5.

The design purposefully splits the retrieval of a numeric amount into *three* 
consecutive calls so that an agent must perform a small reasoning chain:
    1. Resolve the textual metric name            ➜ metric-id
    2. Resolve the reporting year (integer)       ➜ year-id
    3. Fetch the amount for (metric-id, year-id)  ➜ number in millions
Once the two relevant amounts are obtained, the agent can call `compute_ratio`.

Additional helper utilities (e.g. `list_metrics`, `get_total_adjustments`) are
exposed to increase the search space and make the environment less trivial.
"""

from __future__ import annotations

import os
import sqlite3
from functools import lru_cache
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal DB plumbing
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public Tool 1 – resolve metric name ➜ id
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_metric_id(metric_name: str) -> int:
    """Return the *primary-key* id for a given metric name.

    Example
    -------
    >>> get_metric_id("securities borrowed")
    2
    """
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id
        FROM metrics
        WHERE lower(name) = lower(?) AND is_active = 1
        """,
        (metric_name.strip(),),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Metric name not found or not active: '{metric_name}'")
    return int(row[0])


# ---------------------------------------------------------------------------
# Public Tool 2 – resolve reporting year ➜ id
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_year_id(report_year: int) -> int:
    """Return the *primary-key* id for a given calendar/reporting year."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM years WHERE yr = ?", (report_year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year not present in DB: {report_year}")
    return int(row[0])


# ---------------------------------------------------------------------------
# Public Tool 3 – fetch amount once ids are known
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_financing_amount(metric_id: int, year_id: int) -> float:
    """Retrieve the *amount (in millions)* for the (metric_id, year_id) pair."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM financing_amounts
        WHERE metric_id = ? AND year_id = ?
        """,
        (metric_id, year_id),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No financing amount for metric_id={metric_id}, year_id={year_id}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Public Tool 4 – handy ratio helper (business logic)
# ---------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Return *numerator / denominator* rounded to a fixed number of decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating ratio.")
    return round(numerator / denominator, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distractor utilities (increase search space)
# ---------------------------------------------------------------------------

def list_metrics(category: str | None = None) -> List[str]:
    """Return all active metric names; optionally filtered by *category*."""
    conn = _get_ro_connection()
    cur = conn.cursor()
    if category is None:
        cur.execute("SELECT name FROM metrics WHERE is_active = 1 ORDER BY name")
    else:
        cur.execute(
            """
            SELECT name
            FROM metrics
            WHERE is_active = 1 AND lower(category) = lower(?)
            ORDER BY name
            """,
            (category,),
        )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_total_adjustments(metric_id: int, year_id: int) -> float:
    """Return the *sum* of all adjustments for a given (metric_id, year_id).

    This information is **not** required for the current task, but its presence
    makes the environment more realistic and can potentially mislead poorly
    reasoned agents.
    """
    conn = _get_ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(amount), 0.0)
        FROM adjustments
        WHERE metric_id = ? AND year_id = ?
        """,
        (metric_id, year_id),
    )
    val = cur.fetchone()[0]
    conn.close()
    return float(val or 0.0)


# ---------------------------------------------------------------------------
# Helper to expose all callables as *tools* for the agent framework
# ---------------------------------------------------------------------------

__all__ = [
    "get_metric_id",
    "get_year_id",
    "get_financing_amount",
    "compute_ratio",
    "list_metrics",
    "get_total_adjustments",
]
