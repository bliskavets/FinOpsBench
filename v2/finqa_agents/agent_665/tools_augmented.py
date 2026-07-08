import os
import sqlite3
from typing import List, Optional

"""tools_augmented.py
~~~~~~~~~~~~~~~~~~~~~~
High-level, human-readable helper functions that sit on top of the *augmented* synthetic
finance database created by `synthetic_db_generator_augmented.py`.

The goal is to expose *just enough* functionality for an LLM-powered agent to be able to
retrieve the information needed to answer the question, but not so much that the answer
is obvious from a single direct call.  Multiple hops (e.g. discover the correct segment
code ➜ fetch the values ➜ perform a calculation) are required.

IMPORTANT:  Functions that give away the final answer in a single step are deliberately
*not* provided.
"""

# ---------------------------------------------------------------------------
# Configuration & tiny SQL helpers
# ---------------------------------------------------------------------------

# A caller can override the DB location via an environment variable.  Falling back to
# the default makes local development easy.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect():
    """Return a new SQLite connection with FK constraints enforced."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# Internal helper that executes a single-row query and returns the first column.
# Raises ValueError if no result is found so that calling tools can surface an explanatory
# error to the agent.

def _fetch_one(query: str, params: tuple):
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no results – check the supplied parameters.")
    return row[0]


# ---------------------------------------------------------------------------
# Reference-data discovery tools (step 1 in a typical agent workflow)
# ---------------------------------------------------------------------------

def list_metric_names() -> List[str]:
    """Return the names of all metrics stored in the database (e.g. "segment income")."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT metric_name FROM metrics ORDER BY metric_name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def list_segments() -> List[str]:
    """Return the *segment_name* of every segment available (human-readable)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT segment_name FROM segments ORDER BY segment_name;")
    segments = [row[0] for row in cur.fetchall()]
    conn.close()
    return segments


def get_segment_code_by_name(name_substring: str) -> Optional[str]:
    """Return the *segment_code* whose *segment_name* contains the given substring (case-insensitive).

    This is intentionally slightly fuzzy to require an agent to supply an appropriate keyword,
    e.g. "overall" or "company" to discover the code "OVR".
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT segment_code
        FROM segments
        WHERE LOWER(segment_name) LIKE '%' || LOWER(?) || '%'
        ORDER BY segment_code
        LIMIT 1;
        """,
        (name_substring,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Metric-centric value lookup tools (step 2 in a typical workflow)
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> int:
    """Return the internal *metric_id* corresponding to *metric_name*."""
    return int(_fetch_one("SELECT metric_id FROM metrics WHERE metric_name = ?;", (metric_name,)))


def get_financial_value(year: int, metric_name: str, segment_code: str) -> float:
    """Fetch the numeric *value* for a (year, metric_name, segment_code) triplet.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2018)
    metric_name : str
        The metric of interest (e.g. "segment income").
    segment_code : str
        Code of the business segment (e.g. "OVR" for overall).
    """
    metric_id = get_metric_id(metric_name)
    return float(
        _fetch_one(
            """
            SELECT value
            FROM financial_values
            WHERE year = ? AND metric_id = ? AND segment_code = ?;
            """,
            (year, metric_id, segment_code),
        )
    )


# A convenience wrapper that still *requires* the caller to supply the year.  Having both
# functions (discovery ➜ targeted fetch) keeps the trajectory to the answer multi-step.

def get_overall_segment_income(year: int) -> float:
    """Return company-wide (overall) *segment income* for the specified fiscal year."""
    segment_code = "OVR"  # Known constant, but hidden behind abstraction for clarity
    return get_financial_value(year, "segment income", segment_code)


# ---------------------------------------------------------------------------
# Utility maths helper – shared across many finance questions
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Examples
    --------
    >>> calculate_percentage_change(120, 100)
    20.0
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero – cannot compute percentage change.")
    pct = (new_value - old_value) / old_value * 100
    return round(pct, decimals)


# ---------------------------------------------------------------------------
# Additional (distractor) helpers – these are *not* needed for the correct answer but
# might look tempting to an agent.
# ---------------------------------------------------------------------------

def get_random_metric_value(year: int, segment_code: str) -> float:
    """Return the value for an arbitrary *other* metric to clutter the toolset.

    Implementation picks the first metric that is *not* "segment income" just to provide
    something vaguely plausible yet irrelevant to the actual task.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT mv.value
        FROM financial_values AS mv
        JOIN metrics AS m ON m.metric_id = mv.metric_id
        WHERE mv.year = ?
          AND mv.segment_code = ?
          AND m.metric_name != 'segment income'
        LIMIT 1;
        """,
        (year, segment_code),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No random metric value could be found for the specified inputs.")
    return float(row[0])
