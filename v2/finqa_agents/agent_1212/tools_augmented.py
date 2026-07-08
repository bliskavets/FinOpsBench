"""tools_augmented.py
---------------------------------------------------------------------
A richer – and intentionally more confusing – toolbox that works on top
of the *augmented* SQLite schema produced by
`synthetic_db_generator_augmented.py`.

The database now separates **segments** from **financial facts** and 
introduces hierarchy as well as a fair amount of noise.  To encourage an
LLM-style agent to reason in multiple hops we purposefully avoid a
single do-everything function.  Instead, the agent needs to:

1. Map a *segment name* to its **segment_id**.
2. Pull the revenue (in thousands of USD) for that `(year, segment_id)`.
3. Repeat the above for the denominator segment.
4. Convert those two numbers into a percentage.

Several extra utilities are exposed which are *not required* for the
shortest path but could entice a less focused policy into wasting calls.
---------------------------------------------------------------------
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union
import random

DB_PATH = "synthetic_finance.db"  # the same default used by the generator

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exported)
# ---------------------------------------------------------------------------

def _get_connection():
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No row returned for query: %s" % query)
    return row


# ---------------------------------------------------------------------------
# Exported tool functions
# ---------------------------------------------------------------------------

def lookup_segment_id(segment_name: str) -> int:
    """Return the **segment_id** for the given human-readable *segment_name*.

    Example:
        >>> lookup_segment_id("Merchant Services")
        1
    """
    row = _fetch_one(
        """
        SELECT segment_id FROM segments WHERE name = ?
        """,
        (segment_name,),
    )
    return row[0]


def get_segment_children(parent_name: str) -> List[str]:
    """Return a list of *names* for all direct child segments of *parent_name*.

    This is *not* required to answer the target question but can be useful if
    an agent attempts to roll-up numbers manually.
    """
    parent_id = lookup_segment_id(parent_name)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name FROM segments WHERE parent_id = ? ORDER BY name
        """,
        (parent_id,),
    )
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_financial_amount(year: int, segment_id: int) -> int:
    """Return the *amount_thousands* for the specified `(year, segment_id)`.
    Raises *ValueError* if the cell is missing.
    """
    row = _fetch_one(
        """
        SELECT amount_thousands
        FROM financials
        WHERE fiscal_year = ? AND segment_id = ?
        """,
        (year, segment_id),
    )
    return row[0]


def get_amount_for_segment(year: int, segment_name: str) -> int:
    """Wrapper that allows access by segment *name* instead of *id*.

    While this helper compresses two hops into one call, a deliberative
    agent still has to perform the conceptual mapping from the human
    label to the database identifier.
    """
    seg_id = lookup_segment_id(segment_name)
    return get_financial_amount(year, seg_id)


def list_all_segments() -> List[str]:
    """Return every segment name in the catalogue (noise generator)."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM segments ORDER BY name")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_random_year_revenue(segment_name: str) -> Tuple[int, int]:
    """Pick a random fiscal year for *segment_name* and return `(year, amount)`.

    The function is **not** useful for the target query but adds distraction.
    """
    seg_id = lookup_segment_id(segment_name)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fiscal_year, amount_thousands
        FROM financials
        WHERE segment_id = ?
        """,
        (seg_id,),
    )
    rows = cur.fetchall()
    conn.close()
    year, amt = random.choice(rows)
    return year, amt


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float], *, round_to_whole: bool = True) -> str:
    """Utility identical to the basic environment – kept for continuity.

    Returns a string such as "87%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero.")
    pct = (numerator / denominator) * 100
    return f"{round(pct)}%" if round_to_whole else f"{pct:.1f}%"