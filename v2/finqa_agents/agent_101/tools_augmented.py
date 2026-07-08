import os
import sqlite3
from typing import List, Dict

"""
Tools – Augmented Version
=========================
A richer collection of helper functions that sit on top of the *augmented* 
database produced by ``synthetic_db_generator_augmented.py``.  The schema is
no longer a single flat table; data are distributed across three tables:
    Segments(id, name)
    Metrics(id, segment_id, name)
    MetricValues(id, metric_id, year, value)

The functions below purposefully expose only *semantic* operations an analyst
would naturally perform rather than low-level SQL.  To obtain the growth rate
for Aeronautics operating profit between 2010 → 2011 an agent will typically
move through several hops:
    1. list the available business segments
    2. select the "Aeronautics" segment
    3. list the available metrics for that segment
    4. select the "operating_profit" metric
    5. list the years for which that metric is present (to ensure 2010 & 2011)
    6. fetch the two yearly values
    7. compute the percentage growth

Environment variable ``FINANCE_DB_PATH`` can be used to override the location
of the SQLite file (defaults to ``synthetic_finance.db``).
"""

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

def _connect():
    return sqlite3.connect(_DB_PATH)


def _execute_fetchall(query: str, params=()):
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _execute_fetchone(query: str, params=()):
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Query returned no rows: {query} {params}")
    return row

# ---------------------------------------------------------------------------
# Public tools (the ones the agent can call)
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return the list of all business-segment names available in the DB."""
    rows = _execute_fetchall("SELECT name FROM Segments ORDER BY name;")
    return [r[0] for r in rows]


def list_metrics_for_segment(segment_name: str) -> List[str]:
    """Given *segment_name*, return all metric names tracked for that segment."""
    rows = _execute_fetchall(
        """
        SELECT m.name
          FROM Metrics m
          JOIN Segments s ON s.segment_id = m.segment_id
         WHERE s.name = ?
         ORDER BY m.name;
        """,
        (segment_name,),
    )
    if not rows:
        raise ValueError(f"Unknown segment name: {segment_name}")
    return [r[0] for r in rows]


def list_years_for_metric(segment_name: str, metric_name: str) -> List[int]:
    """Return sorted years for which (*segment_name*, *metric_name*) has values."""
    rows = _execute_fetchall(
        """
        SELECT mv.year
          FROM MetricValues mv
          JOIN Metrics   m ON m.metric_id   = mv.metric_id
          JOIN Segments  s ON s.segment_id  = m.segment_id
         WHERE s.name = ? AND m.name = ?
         ORDER BY mv.year;
        """,
        (segment_name, metric_name),
    )
    if not rows:
        raise ValueError(
            f"No data found for metric '{metric_name}' in segment '{segment_name}'"
        )
    return [r[0] for r in rows]


def get_metric_value(segment_name: str, metric_name: str, year: int) -> float:
    """Return the numeric *value* for (*segment*, *metric*, *year*)."""
    row = _execute_fetchone(
        """
        SELECT mv.value
          FROM MetricValues mv
          JOIN Metrics  m ON m.metric_id  = mv.metric_id
          JOIN Segments s ON s.segment_id = m.segment_id
         WHERE s.name = ? AND m.name = ? AND mv.year = ?;
        """,
        (segment_name, metric_name, year),
    )
    return float(row[0])


def calculate_growth_rate(old_value: float, new_value: float) -> float:
    """Compute percentage growth from *old_value* → *new_value* (1-decimal)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute growth rate")
    return round((new_value - old_value) / old_value * 100, 1)


# ---------------------------------------------------------------------------
# Helper (non-essential) utilities – may act as decoys for an unwary agent
# ---------------------------------------------------------------------------

def get_metric_dict_for_year(segment_name: str, year: int) -> Dict[str, float]:
    """Return a mapping {metric_name → value} for *segment* in a given *year*."""
    rows = _execute_fetchall(
        """
        SELECT m.name, mv.value
          FROM MetricValues mv
          JOIN Metrics  m ON m.metric_id  = mv.metric_id
          JOIN Segments s ON s.segment_id = m.segment_id
         WHERE s.name = ? AND mv.year = ?;
        """,
        (segment_name, year),
    )
    return {metric: float(val) for metric, val in rows}


__all__ = [
    "list_segments",
    "list_metrics_for_segment",
    "list_years_for_metric",
    "get_metric_value",
    "calculate_growth_rate",
    # helper/decoy
    "get_metric_dict_for_year",
]