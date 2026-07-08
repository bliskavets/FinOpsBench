#!/usr/bin/env python3
"""
tools_augmented.py

A richer set of helper functions ("tools") that an autonomous agent can invoke
when reasoning over the *augmented* synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

Database schema recap (augmented version)
----------------------------------------
segments(id INTEGER PK, name TEXT UNIQUE)
business_units(id INTEGER PK, segment_id INTEGER → segments.id, name TEXT)
unit_sales(year INTEGER, unit_id INTEGER → business_units.id, sales_millions INTEGER)

Design rationale
----------------
The question we ultimately care about is:
    "What percentage of specialty businesses sales were due to chemicals sales in 2005?"

To make the reasoning path multi-hop we do *not* expose a single one-shot
function that returns the answer directly.  Instead, the agent has to:

1. Discover which business units belong to the requested segment.
2. Retrieve the 2005 sales for *each* of those units and sum them up to get the
   segment total for 2005.
3. Retrieve the 2005 sales for the Chemicals unit (it is one of the units the
   agent will have discovered in step 1).
4. Compute the percentage of Chemicals sales over the total segment sales.

Only high-level, semantically meaningful operations are exposed below.  Direct
SQL access is *not* offered.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal low-level helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database '{DB_PATH}' not found. Run the DB generator first."
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool functions – these are the *only* primitives an agent may call.
# ---------------------------------------------------------------------------

def list_segments() -> List[str]:
    """Return a list of all segment names present in the database."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_business_units_for_segment(segment_name: str) -> List[str]:
    """Return the business-unit names that belong to *segment_name*.

    The search is case-insensitive.
    """
    qry = (
        "SELECT bu.name FROM business_units bu "
        "JOIN segments s ON s.id = bu.segment_id "
        "WHERE LOWER(s.name) = LOWER(?) "
        "ORDER BY bu.name;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(qry, (segment_name,))
        return [row[0] for row in cur.fetchall()]


def get_unit_sales_for_year(unit_name: str, year: int) -> Optional[int]:
    """Return sales (in millions of USD) for *unit_name* in *year*.

    Returns None if either the unit or the year does not exist in the DB.
    """
    qry = (
        "SELECT us.sales_millions "
        "FROM unit_sales us "
        "JOIN business_units bu ON bu.id = us.unit_id "
        "WHERE LOWER(bu.name) = LOWER(?) AND us.year = ?;"
    )
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(qry, (unit_name, year))
        row = cur.fetchone()
        return row[0] if row else None


def compute_percentage(part: int, whole: int) -> int:
    """Return *part* expressed as a percentage of *whole* (rounded)."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    return round(part / whole * 100)

# ---------------------------------------------------------------------------
# Convenience helpers – still safe to expose, but not strictly required.
# ---------------------------------------------------------------------------

def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of the list elements."""
    return sum(numbers)

# ---------------------------------------------------------------------------
# Distraction / non-essential tools (agents might call these, but they do not
# directly help with the target question).  Including them increases the
# branching factor of the tool-choice space.
# ---------------------------------------------------------------------------

def get_random_wood_unit_sales(year: int) -> int:
    """Return the combined Lumber + Plywood sales for the Wood Products segment.

    Purely a distractor – not useful for the specialty-business question – but
    realistic enough to tempt heuristic agents.
    """
    lumber = get_unit_sales_for_year("Lumber", year) or 0
    plywood = get_unit_sales_for_year("Plywood", year) or 0
    return lumber + plywood
