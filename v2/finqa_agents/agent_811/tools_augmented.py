import sqlite3
from typing import List, Tuple, Dict, Any, Optional

"""
A richer set of helper tools built on top of the *augmented* synthetic database.
The goal is to encourage multi-step reasoning: the agent must combine several
primitive calls (id look-ups ➜ value fetch ➜ math helper) in order to obtain the
final answer.

All SQL is kept internal so the agent only interacts with the high-level
functions defined below.
"""

DB_PATH: str = "synthetic_finance.db"  # default location created by synthetic_db_generator_augmented.py

# ---------------------------------------------------------------------------
# Internal helpers (not exposed)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a *new* connection to the SQLite DB (caller must close)."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def find_segment_id(segment_name: str) -> int:
    """Return the unique ID of the reporting segment whose *name* matches the
    supplied string (case-insensitive).

    Example::
        seg_id = find_segment_id("Primary Metals")
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM segments WHERE LOWER(name) = LOWER(?);", (segment_name,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found.")
    return row[0]


def find_asset_category_id(category_name: str) -> int:
    """Return the unique ID of the asset category (case-insensitive)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id FROM asset_categories WHERE LOWER(category_name) = LOWER(?);",
        (category_name,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Asset category '{category_name}' not found.")
    return row[0]


def get_useful_life_years(segment_id: int, category_id: int) -> int:
    """Return *useful_life_years* for the given (segment_id, category_id)
    combination.

    Parameters
    ----------
    segment_id : int
        ID obtained through ``find_segment_id``.
    category_id : int
        ID obtained through ``find_asset_category_id``.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT useful_life_years
        FROM useful_life_values
        WHERE segment_id = ? AND category_id = ?;
        """,
        (segment_id, category_id),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Useful life value for segment_id={segment_id}, category_id={category_id} not found."
        )
    return row[0]


def list_all_segments() -> List[str]:
    """Return the list of *all* segment names present in the database.
    Purely informational/distracting for the current task."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_recent_financials(segment_name: str) -> Dict[str, Any]:
    """Return *one* recent year of financial data for the given segment. This
    provides extra, irrelevant information destined to distract the agent.
    Returned dict keys: fiscal_year, revenue, profit."""
    seg_id = find_segment_id(segment_name)
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fiscal_year, revenue, profit
        FROM segment_financials
        WHERE segment_id = ?
        ORDER BY fiscal_year DESC
        LIMIT 1;
        """,
        (seg_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No financials stored for segment '{segment_name}'.")
    return {"fiscal_year": row[0], "revenue": row[1], "profit": row[2]}


def compute_absolute_difference(value1: int, value2: int) -> int:
    """Return ``abs(value1 - value2)``. A trivial helper that forces an extra
    tool invocation in the agent’s chain of thought."""
    return abs(value1 - value2)


# What we intentionally expose to the agent
__all__ = [
    "find_segment_id",
    "find_asset_category_id",
    "get_useful_life_years",
    "compute_absolute_difference",
    # Extra / distracting tools
    "list_all_segments",
    "get_recent_financials",
]