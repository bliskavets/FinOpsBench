"""tools_augmented.py
================================
High-level, human-readable helper functions that sit on top of the
*augmented* synthetic_finance.db created by
`synthetic_db_generator_augmented.py`.

The guiding idea is to **force multi-hop reasoning**: none of the tools
by itself is able to return *the* final answer.  Instead an agent has to
compose several of them, for example

1. Locate the business segment called "Asset Management" to obtain its
   internal *segment_id*.
2. Retrieve that segment’s revenue for both 2008 and 2009.
3. Feed those two numbers into a generic percentage-change calculator.

Besides the core tools we also expose a few *distractor* helpers that
look useful but are irrelevant to the specific question.  They make the
library feel realistic while increasing the search space.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# Location of the database relative to this file.
DB_PATH = Path(__file__).with_name("synthetic_finance.db")

# ---------------------------------------------------------------------
# Internal low-level helpers (NOT exposed as tools)                     
# ---------------------------------------------------------------------

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {DB_PATH.resolve()}. "
            "Run synthetic_db_generator_augmented.py first."
        )


def _fetchall(sql: str, params: Tuple) -> List[sqlite3.Row]:
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(sql: str, params: Tuple):
    rows = _fetchall(sql, params)
    if not rows:
        raise RuntimeError("Query returned no rows for parameters " + str(params))
    return rows[0]

# ---------------------------------------------------------------------
# ---------------------------  PUBLIC TOOLS  ---------------------------
# ---------------------------------------------------------------------

# 1. SEGMENT DISCOVERY TOOLS ------------------------------------------

def find_segments_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Return list of segments whose *segment_name* contains *keyword*.

    Each list item is a tuple ``(segment_id, segment_name)``.
    Case-insensitive substring match is used.
    """
    sql = """
        SELECT segment_id, segment_name
        FROM segments_catalog
        WHERE LOWER(segment_name) LIKE '%' || LOWER(?) || '%'
        ORDER BY segment_name;
    """
    rows = _fetchall(sql, (keyword,))
    return [(row["segment_id"], row["segment_name"]) for row in rows]


def get_parent_segment(segment_id: int) -> Tuple[int, str] | None:
    """Return the *parent* of the given segment, or ``None`` if top level."""
    sql = """
        SELECT sc2.segment_id, sc2.segment_name
        FROM segments_catalog AS sc1
        LEFT JOIN segments_catalog AS sc2 ON sc1.parent_segment_id = sc2.segment_id
        WHERE sc1.segment_id = ?;
    """
    row = _fetchone(sql, (segment_id,))
    if row["segment_id"] is None:
        return None
    return (row["segment_id"], row["segment_name"])


def list_child_segments(parent_segment_id: int) -> List[Tuple[int, str]]:
    """Return list of *direct* children for the given parent segment."""
    sql = """
        SELECT segment_id, segment_name
        FROM segments_catalog
        WHERE parent_segment_id = ?
        ORDER BY segment_name;
    """
    rows = _fetchall(sql, (parent_segment_id,))
    return [(row["segment_id"], row["segment_name"]) for row in rows]

# 2. REVENUE ACCESS TOOLS --------------------------------------------

def get_segment_revenue(segment_id: int, year: int) -> float:
    """Return revenue (in millions USD) for *segment_id* in *year*."""
    sql = """
        SELECT amount_mil
        FROM segment_revenue
        WHERE segment_id = ? AND year = ?;
    """
    row = _fetchone(sql, (segment_id, year))
    return float(row["amount_mil"])


# 3. GENERIC FINANCIAL MATH TOOLS ------------------------------------

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*.

    Formula: ``(new - old) / old * 100``.  Raises ``ValueError`` if
    *old_value* is zero.
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to calculate percentage change")
    return (new_value - old_value) / old_value * 100.0

# 4. DISTRACTOR / AUXILIARY TOOLS ------------------------------------

def top_segments_by_revenue(year: int, n: int = 3) -> List[Tuple[str, float]]:
    """Return *n* segment names with highest revenue for the given year.
    Purely informational; not needed for the main task."""
    sql = """
        SELECT sc.segment_name, sr.amount_mil
        FROM segment_revenue AS sr
        JOIN segments_catalog AS sc USING (segment_id)
        WHERE sr.year = ?
        ORDER BY sr.amount_mil DESC
        LIMIT ?;
    """
    rows = _fetchall(sql, (year, n))
    return [(row["segment_name"], row["amount_mil"]) for row in rows]


def list_all_financial_statement_line_items(year: int) -> List[Tuple[str, float]]:
    """Return *all* line items for a year from the decorative table.
    Useful as a red herring to test the agent’s focus."""
    sql = """
        SELECT line_item, amount
        FROM financial_statements
        WHERE year = ?
        ORDER BY line_item;
    """
    rows = _fetchall(sql, (year,))
    return [(row["line_item"], row["amount"]) for row in rows]

__all__ = [
    # Core discovery & navigation
    "find_segments_by_keyword",
    "get_parent_segment",
    "list_child_segments",
    # Core numeric access
    "get_segment_revenue",
    # Math helper
    "calculate_percentage_change",
    # Distractors
    "top_segments_by_revenue",
    "list_all_financial_statement_line_items",
]
