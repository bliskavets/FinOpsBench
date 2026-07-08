"""tools_augmented.py

Augmented toolkit built on top of the richer schema that
`synthetic_db_generator_augmented.py` creates.  The toolkit purposefully
splits access into several small, composable calls so that an agent must
chain multiple tool invocations to derive the final answer (average
operating profit for Aeronautics 2008-2010).

All helper functions hide direct SQL and expose a clean natural-language
API that should be understandable by an LLM-agent.  Only a subset of the
functions are strictly necessary for the main task; others add plausible
but irrelevant affordances that can act as decoys.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Utility: execute a query that should return a single row."""
    with sqlite3.connect(_DB_PATH) as conn:
        cursor = conn.execute(query, params)
        return cursor.fetchone()


def _fetch_all(query: str, params: Tuple = tuple()) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cursor = conn.execute(query, params)
        return cursor.fetchall()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

# 1) Segment-centric helpers --------------------------------------------------

def list_all_business_segments() -> List[str]:
    """Returns names of every business segment stored in the system."""
    rows = _fetch_all("SELECT name FROM segments ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """Translates a business segment name (e.g. "Aeronautics") to its numeric identifier."""
    row = _fetch_one("SELECT segment_id FROM segments WHERE name = ?;", (segment_name,))
    if row is None:
        raise ValueError(f"Unknown segment name: {segment_name}")
    return int(row[0])

# 2) Metric-centric helpers ----------------------------------------------------

def list_all_metric_names() -> List[str]:
    """Returns the list of all financial metric names recognised by the system."""
    rows = _fetch_all("SELECT name FROM metrics ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Fetches the internal identifier for a given financial metric (e.g. "operating_profit")."""
    row = _fetch_one("SELECT metric_id FROM metrics WHERE name = ?;", (metric_name,))
    if row is None:
        raise ValueError(f"Unknown metric name: {metric_name}")
    return int(row[0])

# 3) Fact-table access  --------------------------------------------------------

def list_years_with_data(segment_id: int, metric_id: int, start_year: int, end_year: int) -> List[int]:
    """For the provided segment & metric returns every fiscal year between start_year and end_year (inclusive)
    where a value is recorded.  The list is ordered ascending.
    """
    rows = _fetch_all(
        """
        SELECT year FROM segment_metric_yearly
        WHERE segment_id = ? AND metric_id = ? AND year BETWEEN ? AND ?
        ORDER BY year ASC;""",
        (segment_id, metric_id, start_year, end_year),
    )
    return [r[0] for r in rows]


def get_metric_value(segment_id: int, metric_id: int, year: int) -> int:
    """Retrieves the numeric value (in millions) for the given segment-metric-year tuple."""
    row = _fetch_one(
        """SELECT value_mil FROM segment_metric_yearly
               WHERE segment_id = ? AND metric_id = ? AND year = ?;""",
        (segment_id, metric_id, year),
    )
    if row is None:
        raise ValueError(f"No value for segment_id={segment_id}, metric_id={metric_id}, year={year}")
    return int(row[0])

# 4) Distraction helpers -------------------------------------------------------

def list_programs_for_segment(segment_name: str) -> List[str]:
    """Returns all program names (e.g., "F-35 Lightning II") belonging to the specified segment.
    This information is NOT required for the current investigative task but may be useful for
    broader analysis.
    """
    seg_id = get_segment_id(segment_name)
    rows = _fetch_all(
        "SELECT name FROM programs WHERE segment_id = ? ORDER BY name ASC;", (seg_id,)
    )
    return [r[0] for r in rows]


def get_annual_deliveries(program_name: str, year: int) -> int:
    """Returns the number of units delivered for a given program and year (noise function)."""
    row = _fetch_one(
        """
        SELECT d.units FROM deliveries d
        JOIN programs p ON p.program_id = d.program_id
        WHERE p.name = ? AND d.year = ?;""",
        (program_name, year),
    )
    if row is None:
        raise ValueError(f"No delivery data for program={program_name} in year={year}")
    return int(row[0])
