"""tools_augmented.py
Extended toolset built on top of the *augmented* synthetic finance
SQLite database.  The schema is intentionally more normalized than in
`tools.py`; consequently, the agent must chain multiple tool calls to
retrieve the information required to solve the task.

Only *abstractions* over the DB are exposed.  There is **no** direct SQL
exercisable by the agent.  The agent must:  
1. Discover the numeric identifiers for a business segment and a metric
   type.  
2. Use those identifiers to retrieve the metric values for individual
   years.  
3. Aggregate / post-process with general-purpose helper utilities (e.g.,
   arithmetic average).

A handful of auxiliary or distracting tools are provided to increase the
branching factor of the search space while keeping the correct solution
reachable.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Union, Optional
import random

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the (already generated) finance DB."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Public tool definitions – available to the agent
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return the list of all business segment names (alphabetically sorted)."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT name FROM segments ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_segment_id(name: str) -> int:
    """Return the surrogate key (segment_id) for the given segment name."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT segment_id FROM segments WHERE name = ?;", (name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown segment name: {name}")
        return int(row[0])


def list_metric_types() -> List[str]:
    """Return the list of all financial metric type names (alphabetically sorted)."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT name FROM metric_types ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_metric_type_id(metric_name: str) -> int:
    """Return the surrogate key (metric_type_id) for the given metric name."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT metric_type_id FROM metric_types WHERE name = ?;", (metric_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown metric name: {metric_name}")
        return int(row[0])


def list_years_for_segment(segment_name: str) -> List[int]:
    """Return all years for which *any* data exists for the specified segment."""
    seg_id = get_segment_id(segment_name)
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT DISTINCT year FROM financial_metrics WHERE segment_id = ? ORDER BY year;",
            (seg_id,),
        )
        return [int(row[0]) for row in cur.fetchall()]


def get_metric_value(segment_id: int, metric_type_id: int, year: int) -> float:
    """Return the *value* for (segment, metric, year).  Raises if missing."""
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT value FROM financial_metrics
            WHERE segment_id = ? AND metric_type_id = ? AND year = ?;
            """,
            (segment_id, metric_type_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data for segment_id={segment_id}, metric_type_id={metric_type_id}, year={year}"
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Generic numeric helpers
# ---------------------------------------------------------------------------

def compute_average(numbers: List[Union[int, float]]) -> float:
    """Return the arithmetic mean of *numbers* (must be non-empty)."""
    if not numbers:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(numbers) / len(numbers)


# ---------------------------------------------------------------------------
# Distractor / auxiliary tools (not required for the optimal plan)
# ---------------------------------------------------------------------------

def get_random_segment() -> str:
    """Return a random segment name (useful mainly as a distraction)."""
    segments = list_segments()
    return random.choice(segments) if segments else ""


def get_random_metric_type() -> str:
    """Return a random metric type name (another distraction helper)."""
    metrics = list_metric_types()
    return random.choice(metrics) if metrics else ""


def get_metric_value_by_names(segment_name: str, metric_name: str, year: int) -> Optional[float]:
    """Convenience wrapper that combines ID discovery & retrieval in *one* hop.

    This is *not* the recommended path for the agent (it duplicates
    functionality) but is provided to increase the branching factor.  The
    function returns `None` if the combination does not exist.
    """
    try:
        seg_id = get_segment_id(segment_name)
        met_id = get_metric_type_id(metric_name)
        return get_metric_value(seg_id, met_id, year)
    except ValueError:
        return None
