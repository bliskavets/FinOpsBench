"""tools_augmented.py

A richer toolbox built on top of the *augmented* synthetic finance database.  
All routines purposely expose only narrow, task-oriented functionality so an
agent has to compose several tools in sequence to reach the final answer.
"""
from __future__ import annotations

import sqlite3
from typing import Iterable, List, Optional, Sequence, Tuple

_DB_PATH = "synthetic_finance.db"  # default location of the augmented DB


# ---------------------------------------------------------------------------
#                               DB HELPERS
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the synthetic DB."""
    path = db_path or _DB_PATH
    uri = f"file:{path}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#                       STOCK-OPTION–RELATED DATA TOOLS
# ---------------------------------------------------------------------------

def get_stock_option_grants(year: int, db_path: Optional[str] = None) -> List[Tuple[float, int]]:
    """Retrieve all *STOCK_OPTION* grants for a given year.

    Returns a list of tuples **[(fair_value, quantity), ...]**.  The caller is
    expected to combine the data with one of the math helpers such as
    `compute_weighted_average`.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fair_value, quantity
              FROM option_grants
             WHERE grant_year = ? AND grant_type = 'STOCK_OPTION';
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [(float(fv), int(qty)) for fv, qty in rows]


def get_rsu_grants(year: int, db_path: Optional[str] = None) -> List[Tuple[float, int]]:
    """(Distractor) Fetch RSU grant data for the specified year."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fair_value, quantity
              FROM option_grants
             WHERE grant_year = ? AND grant_type = 'RSU';
            """,
            (year,),
        )
        return [(float(fv), int(qty)) for fv, qty in cur.fetchall()]


def get_annual_fair_value_summary(year: int, db_path: Optional[str] = None) -> float:
    """(Convenience) Return pre-computed weighted-average fair value for a year."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT weighted_avg_fair_value FROM option_fair_value_summary WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No summary data for year {year}.")
        return float(row[0])


# ---------------------------------------------------------------------------
#                         GENERIC FINANCIAL METRIC TOOLS
# ---------------------------------------------------------------------------

def get_annual_metric(year: int, metric_name: str, db_path: Optional[str] = None) -> float:
    """Return an arbitrary annual metric value (e.g., volatility) for a year.

    This tool is *not* required for the core solution but is provided to add
    optional branches for an autonomous agent.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_value
              FROM annual_metrics
             WHERE year = ? AND metric_name = ?;
            """,
            (year, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' unavailable for year {year}.")
        return float(row[0])


# ---------------------------------------------------------------------------
#                             MATH / UTILITY TOOLS
# ---------------------------------------------------------------------------

def compute_weighted_average(values: Sequence[float], weights: Sequence[int]) -> float:
    """Compute the weighted average of *values* using *weights*."""
    if len(values) != len(weights):
        raise ValueError("values and weights must be the same length")
    total_weight = sum(weights)
    if total_weight == 0:
        raise ZeroDivisionError("Total weight is zero – cannot compute average.")
    return sum(v * w for v, w in zip(values, weights)) / total_weight


def compute_simple_average(numbers: Iterable[float]) -> float:
    """(Distractor) Compute a plain arithmetic mean of the supplied numbers."""
    nums = list(numbers)
    if not nums:
        raise ValueError("Cannot take average of empty sequence.")
    return sum(nums) / len(nums)


def compute_difference(new_value: float, old_value: float) -> float:
    """Compute *new_value − old_value*."""
    return new_value - old_value


def compute_percentage_change(delta: float, baseline: float) -> float:
    """Convert *delta* into a percentage relative to *baseline*."""
    if baseline == 0:
        raise ZeroDivisionError("Baseline value cannot be zero.")
    return (delta / baseline) * 100.0
