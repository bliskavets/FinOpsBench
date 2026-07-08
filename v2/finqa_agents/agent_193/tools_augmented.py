"""
Augmented Toolset for Synthetic Finance Environment
===================================================
These tools provide *high-level* accessors on top of the augmented
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.

The schema (recap):
    capital_plans(id INTEGER PRIMARY KEY, year INTEGER, description TEXT)
    budget_categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE)
    allocations(id INTEGER PRIMARY KEY,
                plan_id INTEGER,
                category_id INTEGER,
                amount REAL,
                unit TEXT CHECK(unit IN ('billion','million')))
    audit_trail(id INTEGER PRIMARY KEY, allocation_id INTEGER, ...)

The question that will ultimately be asked of an agent is:
    "How much of the 2015 capital plan is for PTC expenditures (as a %)?"

The *direct* numbers are hidden inside `allocations`, referenced by the right
`plan_id` & `category_id`.  Therefore the agent must:
    1. Resolve the plan for 2015      → plan_id
    2. Resolve the category "ptc"      → category_id
    3. Resolve the category "total"    → category_id (for denominator)
    4. Fetch both monetary amounts & their units from allocations.

The toolset below purposefully breaks those retrieval steps into multiple
atomic calls so that answering the question requires **multi-hop reasoning**.
A handful of *distractor* utilities (e.g. audit trail access) are also
exposed to increase the branching factor of possible tool calls.
"""

from __future__ import annotations
import sqlite3
from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# Constants & internal helpers
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"


def _fetchone(query: str, params: Tuple) -> Optional[Tuple]:
    """Execute a query expected to return **at most** one row."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a query returning potentially many rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ===========================================================================
# TOOLS EXPOSED TO THE AGENT
# ===========================================================================


def get_capital_plan_id(year: int) -> int:
    """
    Retrieve the *internal* identifier (plan_id) for the capital plan that
    corresponds to the supplied fiscal **year**.

    Args:
        year (int): fiscal year (e.g. 2015)

    Returns:
        int: primary key of the row in `capital_plans`.
    """
    row = _fetchone("SELECT id FROM capital_plans WHERE year = ?;", (year,))
    if row is None:
        raise ValueError(f"No capital plan found for year {year}.")
    return int(row[0])


def list_budget_categories() -> List[str]:
    """
    Return **all** budget category names available in the catalogue.
    Useful for discovery / enumeration.
    """
    rows = _fetchall("SELECT name FROM budget_categories ORDER BY name;")
    return [r[0] for r in rows]


def get_category_id_by_name(name: str) -> int:
    """
    Translate a human-friendly **category name** (e.g. "ptc", "total") into the
    corresponding internal identifier.
    """
    row = _fetchone("SELECT id FROM budget_categories WHERE name = ?;", (name.lower(),))
    if row is None:
        raise ValueError(f"Category '{name}' does not exist.")
    return int(row[0])


def get_allocations_for_plan(plan_id: int) -> List[Dict]:
    """
    Fetch *all* allocation records linked to a given **plan_id**.

    Returns a list of dictionaries with keys: `category_id`, `amount`, `unit`.
    """
    rows = _fetchall(
        """
        SELECT category_id, amount, unit
        FROM allocations
        WHERE plan_id = ?;
        """,
        (plan_id,),
    )
    return [
        {"category_id": cid, "amount": amt, "unit": unit} for cid, amt, unit in rows
    ]


def get_allocation_amount(plan_id: int, category_id: int) -> Tuple[float, str]:
    """
    Retrieve the *amount* and *unit* ("billion" or "million") for a specific
    `(plan_id, category_id)` pair.
    """
    row = _fetchone(
        """
        SELECT amount, unit
        FROM allocations
        WHERE plan_id = ? AND category_id = ?;
        """,
        (plan_id, category_id),
    )
    if row is None:
        raise ValueError(
            f"No allocation found for plan_id={plan_id} and category_id={category_id}."
        )
    amount, unit = row
    return float(amount), unit


# ---------------------------------------------------------------------------
# Convenience utilities (mathematical, unit conversions)
# ---------------------------------------------------------------------------


def convert_to_millions(amount: float, unit: str) -> float:
    """Convert `amount` to *millions* of dollars based on its unit label."""
    unit_lc = unit.lower().strip()
    if unit_lc == "million":
        return amount
    elif unit_lc == "billion":
        return amount * 1_000.0
    else:
        raise ValueError(f"Unknown monetary unit '{unit}'.")


# ---------------------------------------------------------------------------
# Distracting / non-essential tools (agents may or may not explore these)
# ---------------------------------------------------------------------------


def get_audit_trail_for_allocation(allocation_id: int) -> List[Dict]:
    """
    Return the historical *audit trail* for a given allocation record. This data
    is **not** required to answer the main question but is exposed for realism.
    """
    rows = _fetchall(
        """
        SELECT changed_at, old_amount, new_amount, user
        FROM audit_trail
        WHERE allocation_id = ?
        ORDER BY changed_at DESC;
        """,
        (allocation_id,),
    )
    return [
        {
            "changed_at": ts,
            "old_amount": old_amt,
            "new_amount": new_amt,
            "user": usr,
        }
        for ts, old_amt, new_amt, usr in rows
    ]


def list_available_years() -> List[int]:
    """List all fiscal years for which a capital plan exists."""
    rows = _fetchall("SELECT DISTINCT year FROM capital_plans ORDER BY year;")
    return [r[0] for r in rows]


# The module’s `__all__` controls what gets picked up by reflection-based
# tool loaders (e.g. smol-agents).
__all__ = [
    "get_capital_plan_id",
    "list_budget_categories",
    "get_category_id_by_name",
    "get_allocations_for_plan",
    "get_allocation_amount",
    "convert_to_millions",
    # Extras
    "get_audit_trail_for_allocation",
    "list_available_years",
]
