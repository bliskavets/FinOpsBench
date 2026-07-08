import os
import sqlite3
from typing import List, Optional

"""
Augmented Tools Layer
=====================
These tools sit *on top of* the augmented database produced by
`synthetic_db_generator_augmented.py`.  An agent must combine multiple tool
calls to reconstruct the final answer.  Direct, one-shot helpers that would
return the exact required totals are intentionally **not** exposed.

All monetary results are returned in *millions* of dollars so that components
coming from different raw units (e.g. “thousand”, “dollar”) become comparable.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the agent (kept private)
# ---------------------------------------------------------------------------

def _get_conn():
    return sqlite3.connect(DB_PATH)


def _get_unit_multiplier(unit_name: str) -> Optional[float]:
    """Return the multiplier that converts the given unit into *millions*.
    Example: "thousand" -> 0.001  ( because 1 thousand = 0.001 million )
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT multiplier FROM units WHERE name = ?;", (unit_name,))
    row = cur.fetchone()
    conn.close()
    if row:
        return float(row[0])
    return None


# ---------------------------------------------------------------------------
# Public tool functions – available to the agent
# ---------------------------------------------------------------------------

def list_fee_categories() -> List[str]:
    """Return all unique fee categories that exist in the database, sorted.

    Example: ["construction_and_development", "leasing", "management", ...]
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM fee_categories ORDER BY name ASC;")
    cats = [row[0] for row in cur.fetchall()]
    conn.close()
    return cats


def get_fee_components(year: int, category: str) -> List[str]:
    """Return a list of component names for a *category* in the given year.

    Example: get_fee_components(2016, "management") -> ["base", "bonus"]
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT component
        FROM fees f
        JOIN fee_categories c ON c.id = f.category_id
        WHERE f.year = ? AND c.name = ?
        ORDER BY component ASC;
        """,
        (year, category),
    )
    comps = [row[0] for row in cur.fetchall()]
    conn.close()
    return comps


def get_fee_component_amount(year: int, category: str, component: str) -> Optional[float]:
    """Return **one** component amount converted into *millions* of dollars.

    Example: get_fee_component_amount(2016, "leasing", "bonus") -> 0.6
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT f.amount_raw, u.name
        FROM fees f
        JOIN fee_categories c ON c.id = f.category_id
        JOIN units u           ON u.id = f.unit_id
        WHERE f.year = ? AND c.name = ? AND f.component = ?
        LIMIT 1;
        """,
        (year, category, component),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None

    raw_value, unit_name = row
    multiplier = _get_unit_multiplier(unit_name)
    if multiplier is None:
        return None
    return float(raw_value) * multiplier


def convert_value(value: float, from_unit: str, to_unit: str) -> Optional[float]:
    """Generic unit-conversion helper.

    Converts *value* expressed in *from_unit* into *to_unit* according to the
    multipliers stored in the DB.  Returns None if either unit is unknown.
    """
    mul_from = _get_unit_multiplier(from_unit)
    mul_to   = _get_unit_multiplier(to_unit)
    if mul_from is None or mul_to is None:
        return None
    # First convert to millions, then to the destination unit
    value_in_million = value * mul_from
    return value_in_million / mul_to


# Additional “decoy” tool (irrelevant but plausible) -------------------------

def get_total_expenses(year: int) -> Optional[float]:
    """Return total *expenses* (not fees) for the given year, in millions.
    Provided as a distractor – not needed for the benchmark answer.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT SUM(amount) FROM expenses WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row and row[0] is not None:
        return float(row[0])
    return None


# Explicit tool registry -----------------------------------------------------

__all__ = [
    "list_fee_categories",
    "get_fee_components",
    "get_fee_component_amount",
    "convert_value",
    "get_total_expenses",  # decoy
]
