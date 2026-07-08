import sqlite3
from typing import List, Dict, Tuple

"""
Toolset for the *augmented* synthetic finance database.
These helpers expose higher-level, business-oriented operations that an agent
can compose to eventually retrieve the Aeronautics backlog figures required by
our task.  They purposefully hide raw SQL and instead provide semantic
abstractions.

Guiding idea
------------
Even though the underlying DB schema stores monthly backlog values keyed by a
numeric *segment_id*, the agent only manipulates human-readable segment names
("Aeronautics", "Space Systems", …).  To reach the answer, the agent will have
to:
  1. Discover that the *Aeronautics* segment exists (via `list_segments`).
  2. Inspect which calendar years contain a *December* backlog entry for that
     segment (`list_years_with_backlog`).
  3. Fetch December backlog numbers for the target years (`get_monthly_backlog`).
  4. Compute the arithmetic mean (`average`).

Several distraction utilities dealing with unrelated financial metrics are also
exposed to increase the branching factor of the tool-use search space.
"""

###############################################################################
# Internal helpers (not exported)
###############################################################################

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Open the SQLite database in immutable read-only mode."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


def _get_segment_id(cur: sqlite3.Cursor, segment_name: str) -> int:
    cur.execute("SELECT segment_id FROM segments WHERE name = ?;", (segment_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown business segment: {segment_name}")
    return int(row[0])

###############################################################################
# Public tool functions
###############################################################################

def list_segments() -> List[str]:
    """Return the names of all business segments stored in the finance DB."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name ASC;")
    segments = [row[0] for row in cur.fetchall()]
    conn.close()
    return segments


def list_years_with_backlog(segment_name: str) -> List[int]:
    """List *calendar years* for which a December (month=12) backlog entry exists
    for the given business *segment_name*.
    """
    conn = _get_connection()
    cur = conn.cursor()
    seg_id = _get_segment_id(cur, segment_name)
    cur.execute(
        """
        SELECT year
        FROM   backlog_history
        WHERE  segment_id = ? AND month = 12
        ORDER BY year ASC;
        """,
        (seg_id,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_monthly_backlog(segment_name: str, year: int, month: int) -> int:
    """Retrieve the backlog (in millions) for *segment_name* at a specific
    calendar *year* and *month* (1-12).
    """
    if not (1 <= month <= 12):
        raise ValueError("month must be an integer between 1 and 12")
    conn = _get_connection()
    cur = conn.cursor()
    seg_id = _get_segment_id(cur, segment_name)
    cur.execute(
        """
        SELECT backlog_million
        FROM   backlog_history
        WHERE  segment_id = ? AND year = ? AND month = ?;
        """,
        (seg_id, year, month),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No backlog entry found for {segment_name} in {year}-{month:02d}"
        )
    return int(row[0])


# ---------------------------------------------------------------------------
# Generic utilities
# ---------------------------------------------------------------------------

def average(values: List[int]) -> float:
    """Return the arithmetic mean of *values* (non-empty list)."""
    if not values:
        raise ValueError("average() received an empty list")
    return sum(values) / len(values)


# ---------------------------------------------------------------------------
# Distraction helpers (financial metrics – *not* needed to answer the question)
# ---------------------------------------------------------------------------

def list_financial_metrics() -> List[str]:
    """Return all names of financial metrics present in the database
    (e.g. 'net_sales', 'operating_profit')."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM financial_metrics ORDER BY name ASC;")
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def get_metric_value(metric_name: str, segment_name: str, year: int) -> int:
    """Retrieve a numeric *value* for the specified *metric_name*, *segment_name*
    and *year*.  Provided for completeness; irrelevant to backlog questions."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT metric_id FROM financial_metrics WHERE name = ?;", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown financial metric: {metric_name}")
    metric_id = int(row[0])

    seg_id = _get_segment_id(cur, segment_name)
    cur.execute(
        """
        SELECT value
        FROM   metric_values
        WHERE  metric_id = ? AND segment_id = ? AND year = ?;
        """,
        (metric_id, seg_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No value for metric '{metric_name}' – segment '{segment_name}' – year {year}"
        )
    return int(row[0])

###############################################################################
# Public export list (for smol-agents autodiscovery)
###############################################################################

__all__ = [
    # Core backlog-related helpers
    "list_segments",
    "list_years_with_backlog",
    "get_monthly_backlog",
    "average",
    # Distractions
    "list_financial_metrics",
    "get_metric_value",
]
