import sqlite3
from typing import Dict, List, Tuple

"""
Augmented Tool Set
==================
All helper functions in this file are *abstractions* on top of the SQLite
schema created by `synthetic_db_generator_augmented.py`.  No function exposes
raw SQL to the caller – the agent only sees high-level capabilities that it can
string together to solve the task.

Unit Conventions
----------------
The underlying database stores money amounts in two different units in order to
mislead naïve agents.
    • USD_MILLIONS   → number represents millions of U.S. dollars
    • USD_THOUSANDS  → number represents thousands of U.S. dollars

The management discussion & analysis (MD&A) paragraph from which the problem
is derived presents final answers in *pseudo-millions* – every backlog figure
shown in that paragraph has one extra trailing zero compared with the canonical
“millions” representation.  Therefore, the canonical transformation rules are: 
    USD_MILLIONS   → multiply by 10
    USD_THOUSANDS  → divide by 100  (because 1,000 × 10 = 10,000)

All monetary-conversion logic is encapsulated in `convert_value_to_reporting_units`.
The agent is expected to call this helper after it has pulled a value from the
DB.
"""

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the language model)
# ---------------------------------------------------------------------------

def _get_ro_connection():
    """Return a *read-only* SQLite connection via URI syntax."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _segment_id(cursor: sqlite3.Cursor, seg_name: str) -> int:
    cursor.execute("SELECT id FROM segments WHERE name = ?;", (seg_name,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Unknown business segment: {seg_name}")
    return row[0]


def _metric_id(cursor: sqlite3.Cursor, metric_name: str) -> int:
    cursor.execute("SELECT id FROM metric_definitions WHERE name = ?;", (metric_name,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Unknown metric: {metric_name}")
    return row[0]

# ---------------------------------------------------------------------------
# Public tools (available to the agent)
# ---------------------------------------------------------------------------

def list_business_segments() -> List[str]:
    """Return the list of business-segment short names (e.g. ["AERO", "MFC", …])."""
    with _get_ro_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def list_metrics() -> List[str]:
    """Return the list of all metric names defined in the system."""
    with _get_ro_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM metric_definitions ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


def list_years_for_segment_metric(segment: str, metric: str) -> List[int]:
    """Return every fiscal year for which *segment* has records for *metric*."""
    with _get_ro_connection() as con:
        cur = con.cursor()
        seg_id = _segment_id(cur, segment)
        met_id = _metric_id(cur, metric)
        cur.execute(
            "SELECT year FROM financial_metrics WHERE segment_id = ? AND metric_id = ? ORDER BY year ASC;",
            (seg_id, met_id),
        )
        return [row[0] for row in cur.fetchall()]


def fetch_metric_value(segment: str, metric: str, year: int) -> Tuple[int, str]:
    """Retrieve the (*value*, *unit*) tuple for a given segment/metric/year.

    Example
    -------
    >>> fetch_metric_value("MFC", "backlog_year_end", 2013)
    (15000, "USD_MILLIONS")
    """
    with _get_ro_connection() as con:
        cur = con.cursor()
        seg_id = _segment_id(cur, segment)
        met_id = _metric_id(cur, metric)
        cur.execute(
            """
            SELECT value, unit
            FROM   financial_metrics
            WHERE  segment_id = ? AND metric_id = ? AND year = ?;
            """,
            (seg_id, met_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry for segment={segment}, metric={metric}, year={year}"
            )
        return row[0], row[1]


def convert_value_to_reporting_units(value: int, unit: str) -> int:
    """Convert *value* expressed in *unit* into the presentation format used in the MD&A.

    Rules
    -----
    • USD_MILLIONS   → multiply by 10
    • USD_THOUSANDS  → divide by 100 (integer division)
    • Any other unit → returned unchanged.
    """
    if unit == "USD_MILLIONS":
        return value * 10
    if unit == "USD_THOUSANDS":
        return value // 100  # 1,000 / 100 = 10 – maintains integer arithmetic
    return value


def compute_arithmetic_mean(numbers: List[int]) -> int:
    """Return the floor of the arithmetic mean of *numbers* (all ints)."""
    if not numbers:
        raise ValueError("Input list is empty – cannot compute mean.")
    return sum(numbers) // len(numbers)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools
# ---------------------------------------------------------------------------

def fetch_quarterly_backlog(segment: str, year: int, quarter: str) -> Tuple[int, str]:
    """Return backlog for *segment* at end of given *quarter* (Q1–Q4).

    The quarter argument is case-insensitive.  Values are returned as
    (*value*, *unit*) similar to `fetch_metric_value`.
    """
    quarter = quarter.strip().upper()
    if quarter not in {"Q1", "Q2", "Q3", "Q4"}:
        raise ValueError("Quarter must be one of Q1, Q2, Q3, Q4.")
    metric_name = f"backlog_{quarter.lower()}"
    return fetch_metric_value(segment, metric_name, year)


def list_all_metrics_for_segment(segment: str) -> Dict[str, List[int]]:
    """Return a mapping {metric_name → [years]} for which *segment* has data.

    This helper is meant to produce a large amount of information; it may be
    overwhelming and hence is deliberately provided as a potential distraction.
    """
    with _get_ro_connection() as con:
        cur = con.cursor()
        seg_id = _segment_id(cur, segment)
        cur.execute(
            """
            SELECT m.name, fm.year
            FROM   financial_metrics  AS fm
            JOIN   metric_definitions AS m ON m.id = fm.metric_id
            WHERE  fm.segment_id = ?
            ORDER BY m.name, fm.year;
            """,
            (seg_id,),
        )
        mapping: Dict[str, List[int]] = {}
        for metric_name, yr in cur.fetchall():
            mapping.setdefault(metric_name, []).append(yr)
        return mapping
