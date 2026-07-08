import os
import sqlite3
from typing import List, Tuple, Optional

"""
Augmented toolset for interacting with the richer synthetic_finance.db schema.
The helper functions deliberately expose only high-level operations – they do NOT
allow free-form SQL execution.  An agent must chain several of them to derive
answers, ideally in multiple hops.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exported)
# ---------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple) -> List[Tuple]:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def resolve_index_alias(alias: str) -> int:
    """
    Resolve a user-provided alias (or canonical name) to the internal `indices.id`.

    The lookup proceeds in two steps:
        1. Exact match against `indices.name` (case-insensitive)
        2. Match against `index_aliases.alias` (case-insensitive)

    Args:
        alias: Any string that might refer to a known index / security.

    Returns:
        Integer primary-key id from the `indices` table.
    """
    # Try canonical name first
    row = _fetch_one(
        "SELECT id FROM indices WHERE LOWER(name) = LOWER(?) LIMIT 1;", (alias,)
    )
    if row:
        return row[0]

    # Try alias table
    row = _fetch_one(
        """
        SELECT index_id
        FROM index_aliases
        WHERE LOWER(alias) = LOWER(?)
        LIMIT 1;
        """,
        (alias,),
    )
    if row:
        return row[0]

    raise ValueError(f"Alias or index name '{alias}' not found in the database.")


def get_yearly_values_for_index(index_id: int, start_year: int, end_year: int) -> List[float]:
    """
    Retrieve a chronologically-ordered list of year-end values for the given
    index *id* between the inclusive years provided.
    """
    rows = _fetch_all(
        """
        SELECT value
        FROM index_values_yearly
        WHERE index_id = ? AND year BETWEEN ? AND ?
        ORDER BY year ASC;
        """,
        (index_id, start_year, end_year),
    )
    if not rows:
        raise ValueError("No yearly data found for supplied parameters.")
    return [r[0] for r in rows]


def calculate_percentage_return(initial_value: float, final_value: float) -> float:
    """Standard percentage-return calculation utility."""
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero.")
    return (final_value - initial_value) / initial_value * 100.0

# --------------------------- Distractor / auxiliary tools ---------------------------

def list_all_index_names() -> List[str]:
    """Return the canonical names of every index in the database – useful but noisy."""
    rows = _fetch_all("SELECT name FROM indices ORDER BY name;", tuple())
    return [r[0] for r in rows]


def get_quarterly_values(index_id: int, year: int) -> List[Tuple[int, float]]:
    """
    Return (quarter, value) tuples for a given year.  Irrelevant for the target
    question but offered as potential distraction.
    """
    rows = _fetch_all(
        """
        SELECT quarter, value
        FROM index_values_quarterly
        WHERE index_id = ? AND year = ?
        ORDER BY quarter ASC;
        """,
        (index_id, year),
    )
    return [(q, v) for q, v in rows]


__all__ = [
    "resolve_index_alias",
    "get_yearly_values_for_index",
    "calculate_percentage_return",
    "list_all_index_names",
    "get_quarterly_values",
]