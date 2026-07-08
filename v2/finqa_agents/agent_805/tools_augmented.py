import sqlite3
from typing import List, Union, Dict, Any

"""
A richer toolset that sits on top of the *augmented* synthetic database produced
by `synthetic_db_generator_augmented.py`.

Design notes
------------
1.  Raw SQL is never exposed.  Agents must compose multiple tool calls to
    navigate through the data.
2.  Several "distractor" helpers (e.g. quarter-level metrics) are offered so
    that naïve strategies may follow dead-ends.
3.  All public helpers are declared in the `__all__` list so that frameworks
    such as *smolagents* can auto-discover the available toolkit.
"""

DB_FILE = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers – *not* exported via __all__
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Union[tuple, list] = ()) -> Any:
    """Run a SELECT expected to yield a single cell."""
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No data found for given parameters")
    return row[0]


def _fetch_all(query: str, params: Union[tuple, list] = ()) -> List[tuple]:
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return the names of every business segment available in the db."""
    rows = _fetch_all("SELECT name FROM business_segments ORDER BY name")
    return [r[0] for r in rows]


def list_available_metrics() -> List[str]:
    """Return all metric identifiers that can be queried (e.g. 'net_sales')."""
    rows = _fetch_all("SELECT name FROM metrics ORDER BY name")
    return [r[0] for r in rows]


def list_years_for_segment_metric(segment_name: str, metric_name: str) -> List[int]:
    """Return every calendar year for which *segment_name* has a value for
    *metric_name* in the **annual** fact table.
    """
    query = (
        """
        SELECT fy.calendar_year
        FROM segment_metrics sm
        JOIN business_segments bs ON bs.segment_id = sm.segment_id
        JOIN fiscal_years fy       ON fy.year_id     = sm.year_id
        JOIN metrics m            ON m.metric_id    = sm.metric_id
        WHERE bs.name = ? AND m.name = ?
        ORDER BY fy.calendar_year
        """
    )
    rows = _fetch_all(query, (segment_name, metric_name))
    return [r[0] for r in rows]


def get_metric_value_for_segment_year(segment_name: str, calendar_year: int, metric_name: str) -> float:
    """Return the **annual** value for a given business segment / calendar year / metric.
    Raises ValueError if the triple is not present.
    """
    query = (
        """
        SELECT sm.value
        FROM segment_metrics sm
        JOIN business_segments bs ON bs.segment_id = sm.segment_id
        JOIN fiscal_years fy       ON fy.year_id     = sm.year_id
        JOIN metrics m            ON m.metric_id    = sm.metric_id
        WHERE bs.name = ? AND fy.calendar_year = ? AND m.name = ?
        """
    )
    return float(_fetch_one(query, (segment_name, calendar_year, metric_name)))


# -------------------- Auxiliary math helpers -------------------------------

def compute_average(numbers: List[Union[int, float]]) -> float:
    """Arithmetic mean of a non-empty list."""
    if not numbers:
        raise ValueError("Cannot compute average of an empty list")
    return sum(numbers) / len(numbers)


def round_to_int(value: float) -> int:
    """Standard rounding to the nearest integer (banker-style not required)."""
    return int(round(value))


# -------------------- Distraction helpers ----------------------------------

def get_metric_value_for_segment_quarter(
    segment_name: str, calendar_year: int, quarter: int, metric_name: str
) -> float:
    """Quarter-level metric (largely irrelevant for the main question but
    plausible enough to mislead shallow planning)."""
    if quarter not in (1, 2, 3, 4):
        raise ValueError("Quarter must be between 1 and 4")
    query = (
        """
        SELECT qm.value
        FROM quarter_metrics qm
        JOIN business_segments bs ON bs.segment_id = qm.segment_id
        JOIN fiscal_years fy       ON fy.year_id     = qm.year_id
        JOIN metrics m            ON m.metric_id    = qm.metric_id
        WHERE bs.name = ? AND fy.calendar_year = ? AND qm.quarter = ? AND m.name = ?
        """
    )
    return float(_fetch_one(query, (segment_name, calendar_year, quarter, metric_name)))


def list_segments_with_backlog_above(threshold: float, calendar_year: int) -> List[str]:
    """Return names of segments whose backlog exceeds *threshold* during a
    given year.  Intended as noise – not required for the main task."""
    query = (
        """
        SELECT bs.name
        FROM segment_metrics sm
        JOIN business_segments bs ON bs.segment_id = sm.segment_id
        JOIN fiscal_years fy       ON fy.year_id     = sm.year_id
        JOIN metrics m            ON m.metric_id    = sm.metric_id
        WHERE fy.calendar_year = ? AND m.name = 'backlog' AND sm.value > ?
        ORDER BY bs.name
        """
    )
    rows = _fetch_all(query, (calendar_year, threshold))
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Export list (tools that the agent can see)
# ---------------------------------------------------------------------------
__all__ = [
    # discovery helpers
    "list_business_segments",
    "list_available_metrics",
    "list_years_for_segment_metric",
    # core accessors
    "get_metric_value_for_segment_year",
    # maths helpers
    "compute_average",
    "round_to_int",
    # distractors
    "get_metric_value_for_segment_quarter",
    "list_segments_with_backlog_above",
]
