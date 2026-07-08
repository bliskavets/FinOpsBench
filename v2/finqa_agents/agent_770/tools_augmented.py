import sqlite3
from typing import Dict, List, Optional

"""
A richer (and intentionally more granular) tool-kit that surfaces the
information stored in the *augmented* synthetic database produced by
`synthetic_db_generator_augmented.py`.

The goal is to force the agent to perform multiple reasoning hops.  For
instance, in order to obtain a numeric metric value for a given segment and
fiscal year, the agent must:
   1. Resolve the segment name to its `segment_id`
   2. Resolve the metric canonical name to its `metric_id`
   3. Use both IDs (plus the fiscal year) to pull the actual figure from
      `metric_values`.
Only then can the agent call `compute_percentage_change` to derive the final
answer.

A handful of supplementary / potentially distracting helpers are provided so
that simple breadth-first search agents might take a wrong turn.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Low-level helpers (not exposed as tools, kept internal)                    #
###############################################################################

def _connect():
    return sqlite3.connect(DB_PATH)

###############################################################################
# Tool definitions                                                           #
###############################################################################

def list_available_segments() -> List[str]:
    """Return the list of all segment names present in the DB."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT segment_name FROM segments ORDER BY segment_name")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_metrics() -> List[str]:
    """Return a list of canonical metric names stored in the DB."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT canonical_name FROM metrics ORDER BY canonical_name")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def resolve_segment_id(segment_name: str) -> Optional[int]:
    """Map a human segment name to its internal `segment_id`.  Returns None if not found."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM segments WHERE LOWER(segment_name)=LOWER(?)", (segment_name,)
        )
        row = cur.fetchone()
        return int(row[0]) if row else None
    finally:
        conn.close()


def resolve_metric_id(metric_canonical_name: str) -> Optional[int]:
    """Map a canonical metric name to its internal `metric_id`.  Returns None if not found."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM metrics WHERE LOWER(canonical_name)=LOWER(?)", (metric_canonical_name,)
        )
        row = cur.fetchone()
        return int(row[0]) if row else None
    finally:
        conn.close()


def get_metric_value_by_ids(metric_id: int, segment_id: int, fiscal_year: int) -> Optional[float]:
    """Fetch the numeric value (in millions USD) for the given IDs and year."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT mv.value
              FROM metric_values mv
              JOIN fiscal_years fy ON mv.fiscal_year_id = fy.id
             WHERE mv.metric_id = ?
               AND mv.segment_id = ?
               AND fy.year       = ?
            """,
            (metric_id, segment_id, fiscal_year),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Convenience wrappers (higher level)                                        
# ---------------------------------------------------------------------------

def get_metric_value(metric_name: str, segment_name: str, fiscal_year: int) -> Optional[float]:
    """High-level helper combining the three lower-level resolution steps."""
    metric_id = resolve_metric_id(metric_name)
    segment_id = resolve_segment_id(segment_name)
    if metric_id is None or segment_id is None:
        return None
    return get_metric_value_by_ids(metric_id, segment_id, fiscal_year)


def compute_percentage_change(old_value: float, new_value: float, round_to_int: bool = True) -> float:
    """Compute percentage change from old to new. Negative denotes a decrease."""
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    pct = (new_value - old_value) / old_value * 100
    return round(pct) if round_to_int else pct

# ---------------------------------------------------------------------------
# Potentially distracting / supplementary tools                              
# ---------------------------------------------------------------------------

def get_average_metric_for_segment(metric_name: str, segment_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the arithmetic mean of a metric for a segment across a year range (inclusive)."""
    metric_id = resolve_metric_id(metric_name)
    segment_id = resolve_segment_id(segment_name)
    if metric_id is None or segment_id is None:
        return None

    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(mv.value)
              FROM metric_values mv
              JOIN fiscal_years fy ON mv.fiscal_year_id = fy.id
             WHERE mv.metric_id = ?
               AND mv.segment_id = ?
               AND fy.year BETWEEN ? AND ?
            """,
            (metric_id, segment_id, start_year, end_year),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else None
    finally:
        conn.close()


def list_years_for_metric_segment(metric_name: str, segment_name: str) -> List[int]:
    """Return the list of fiscal years for which we have a value for (metric, segment)."""
    metric_id = resolve_metric_id(metric_name)
    segment_id = resolve_segment_id(segment_name)
    if metric_id is None or segment_id is None:
        return []

    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year
              FROM metric_values mv
              JOIN fiscal_years fy ON mv.fiscal_year_id = fy.id
             WHERE mv.metric_id = ?
               AND mv.segment_id = ?
             ORDER BY fy.year
            """,
            (metric_id, segment_id),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
