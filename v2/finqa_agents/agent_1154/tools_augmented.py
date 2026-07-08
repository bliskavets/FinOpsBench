"""tools_augmented.py
Extended toolset for the *augmented* synthetic finance database.  The goals
are two–fold:
  1. Provide every building-block that is strictly necessary to arrive at the
     answer to the target question.
  2. Offer a handful of plausible yet ultimately irrelevant utilities so that
     a naïve agent might be lured onto unproductive branches.

Each public helper is documented with a concise natural-language doc-string so
that an LLM can decide whether or not to call it.  The module purposefully
keeps the abstraction barrier above raw SQL – agents do NOT see any SQL.
"""
from __future__ import annotations

import sqlite3
import random
from typing import List, Dict, Tuple, Optional

_DB_PATH = "synthetic_finance.db"
_RANDOM = random.Random(0)

###############################################################################
# ---------------------------  INTERNAL HELPERS  --------------------------- #
###############################################################################

def _fetch_one(query: str, params: tuple) -> Optional[float | str]:
    """Internal convenience wrapper that runs a query expected to return one row."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# -----------------------------  CORE TOOLS  ------------------------------- #
###############################################################################

# The following four primitives are sufficient (in combination) to compute the
# sought percentage, but no *single* call reveals the final answer outright.

def list_components_for_category(category_name: str) -> List[str]:
    """Return the *names* of every component that belongs to a given category."""
    rows = _fetch_all(
        """
        SELECT cmp.name
        FROM components AS cmp
        JOIN categories AS cat ON cat.id = cmp.category_id
        WHERE LOWER(cat.name) = LOWER(?)
        ORDER BY cmp.name
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_component_amount(year: int, component_name: str) -> Optional[float]:
    """Retrieve the dollar *amount* linked to a (year, component) pair."""
    amt = _fetch_one(
        """
        SELECT ca.amount
        FROM component_amounts AS ca
        JOIN components AS c ON c.id = ca.component_id
        WHERE ca.year = ? AND LOWER(c.name) = LOWER(?)
        """,
        (year, component_name),
    )
    return amt


def get_total_amount(year: int, total_type: str = "total regulatory liabilities") -> Optional[float]:
    """Return a pre-aggregated *total* for the specified year and total_type."""
    return _fetch_one(
        """SELECT amount FROM totals WHERE year = ? AND LOWER(total_type) = LOWER(?)""",
        (year, total_type),
    )


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> Optional[float]:
    """Utility math helper – converts a fraction to % while guarding against 0-division."""
    if denominator == 0:
        return None
    return round(numerator / denominator * 100, decimals)

###############################################################################
# --------------------------  QUALITY-OF-LIFE  ----------------------------- #
###############################################################################

def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of floats."""
    return float(sum(numbers))

###############################################################################
# -----------------------------  DISTRACTORS  ------------------------------ #
###############################################################################

def get_random_comment_snippet() -> str:
    """Return a random line of *commentary* (irrelevant to financial figures)."""
    rows = _fetch_all("SELECT body FROM commentary")
    if not rows:
        return ""
    return _RANDOM.choice(rows)[0]


def list_regulatory_events(limit: int = 5) -> List[str]:
    """Return the description of a handful of recent regulatory events (noise)."""
    rows = _fetch_all(
        """
        SELECT description
        FROM regulatory_events
        ORDER BY event_date DESC, event_id DESC
        LIMIT ?
        """,
        (limit,),
    )
    return [r[0] for r in rows]
