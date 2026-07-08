import sqlite3
from typing import List, Optional, Tuple

"""
Tools for interacting with the augmented synthetic_finance.db database that was
created by ``synthetic_db_generator_augmented.py``.

The schema is intentionally normalised and noisy:
  • ``segments``            – master list of segment entities.
  • ``segment_aliases``      – alternate human-readable names ("gfs", "global financial solutions", …).
  • ``financials``           – revenues per segment per year (in millions).
  • ``totals``               – consolidated revenues per year (in millions).

The question we ultimately want to solve is:
    "What percentage of total consolidated revenues was GFS segment in 2017?"

The tools below deliberately expose the data through multiple abstractions so
that an agent must perform a multi-hop retrieval path:
  1. Resolve the user-supplied name (alias) to an internal ``segment_id``.
  2. Fetch the revenue for that ``segment_id`` and the requested year.
  3. Fetch the consolidated total for the same year.
  4. Calculate the percentage.

Extra utilities are provided as mild distractions or for potential re-use in
other questions – they do NOT help solve the current task directly.
"""

###############################################################################
# Configuration                                                               #
###############################################################################

DB_PATH = "synthetic_finance.db"  # Default location; may be changed at runtime

###############################################################################
# Internal helpers (not exposed to the agent)                                 #
###############################################################################

def _run_query_single(query: str, params: Tuple) -> Optional[Tuple]:
    """Run an SQLite query expected to return at most one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _ensure_found(row: Optional[Tuple], err_msg: str):
    if row is None:
        raise ValueError(err_msg)
    return row

###############################################################################
# Exposed toolkit                                                             #
###############################################################################

def resolve_segment_alias(alias: str) -> int:
    """
    Resolve a human-readable segment *alias* (e.g., "gfs", "global financial solutions")
    to the internal *segment_id* used in the database.

    Example
    -------
    >>> resolve_segment_alias("gfs")
    2  # (actual ID may differ – function guarantees consistency)
    """
    q = """
        SELECT s.segment_id
        FROM segment_aliases a
        JOIN segments s   ON s.segment_id = a.segment_id
        WHERE lower(a.alias) = lower(?)
    """
    row = _run_query_single(q, (alias,))
    return _ensure_found(row, f"Alias '{alias}' not found in database")[0]


def fetch_revenue(segment_id: int, year: int) -> float:
    """
    Retrieve the revenue (in millions) for the specified (segment_id, year).

    Parameters
    ----------
    segment_id : int
        Primary-key identifier from the ``segments`` table.
    year : int
        Fiscal year of interest.
    """
    q = """
        SELECT revenue_mn
        FROM financials
        WHERE segment_id = ? AND year = ?
    """
    row = _run_query_single(q, (segment_id, year))
    return _ensure_found(row, "Revenue entry not found")[0]


def fetch_total_revenue(year: int) -> float:
    """Return the consolidated total revenue (in millions) for the given year."""
    q = "SELECT total_mn FROM totals WHERE year = ?"
    row = _run_query_single(q, (year,))
    return _ensure_found(row, "Total revenue for the requested year not found")[0]


def compute_percentage(part: float, whole: float, decimals: int = 0, include_symbol: bool = True) -> str:
    """
    Compute what percentage *part* represents of *whole*.

    If *decimals* is zero (default) the value is rounded to the nearest integer.
    When *include_symbol* is True (default), a trailing percent sign is appended.
    """
    if whole == 0:
        raise ValueError("Denominator (whole) cannot be zero when computing a percentage.")
    factor = 10 ** decimals
    perc = round((part / whole) * 100 * factor) / factor
    return f"{perc}{'%' if include_symbol else ''}"

###############################################################################
# Supplementary / distracting utilities (may not be needed for the answer)    #
###############################################################################

def list_segments_by_category(category: str) -> List[str]:
    """Return all segment *names* that belong to the given category label."""
    q = "SELECT name FROM segments WHERE lower(category) = lower(?) ORDER BY name"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(q, (category,))
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def latest_year_with_data(segment_id: int) -> int:
    """Return the latest fiscal year available in ``financials`` for this segment."""
    q = """
        SELECT MAX(year) FROM financials WHERE segment_id = ?
    """
    row = _run_query_single(q, (segment_id,))
    return _ensure_found(row, "Segment has no financial records")[0]

###############################################################################
# Tool registry (discovered by the agent framework)                           #
###############################################################################

AVAILABLE_TOOLS: List = [
    resolve_segment_alias,
    fetch_revenue,
    fetch_total_revenue,
    compute_percentage,
    # supplementary / distractors
    list_segments_by_category,
    latest_year_with_data,
]
