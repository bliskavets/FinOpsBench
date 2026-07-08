"""
Tools (augmented)
=================
High-level helper functions that an agent can invoke to retrieve facts from
``synthetic_finance.db`` produced by *synthetic_db_generator_augmented.py*.

The goal of this toolbox is twofold:
1.  Provide everything that is **sufficient** – though not necessarily
    minimal – for correctly answering the question:
       «Considering the *total* unconditional purchase obligations, what
        percentage relates to helium purchases?»
2.  Add further, potentially distracting utilities that touch other pieces of
    data in the schema so that an agent must choose the right path.

All functions purposefully hide the underlying SQL so that an agent reasons
strictly at the business-concept level.  None of them allows arbitrary SQL
execution.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# CONSTANTS & INTERNAL HELPERS
# ---------------------------------------------------------------------------
DB_PATH: str = "synthetic_finance.db"  # default relative location

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Any]:
    """Run *query* (expected to return a single row × single column)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# CORE TOOLS – LIKELY NEEDED FOR THE CORRECT PLAN
# ---------------------------------------------------------------------------

def get_total_unconditional_purchase_obligations() -> float:
    """Return the *aggregate* unconditional purchase-obligation amount (all years)."""
    value = _fetch_one(
        "SELECT amount FROM purchase_schedule WHERE year = 'total';"
    )
    if value is None:
        raise RuntimeError("Total obligations not present in DB.")
    return float(value)


def list_obligation_categories() -> List[str]:
    """Return the names of all registered obligation categories (e.g. 'helium')."""
    rows = _fetch_all("SELECT name FROM obligation_categories ORDER BY name;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Internal helper: map *category_name* → table primary-key id."""
    value = _fetch_one(
        "SELECT id FROM obligation_categories WHERE name = ?;", (category_name,)
    )
    if value is None:
        raise ValueError(f"Unknown obligation category: {category_name!r}")
    return int(value)


def get_obligation_items_for_category(category_name: str) -> List[Dict[str, Any]]:
    """Return every obligation record that belongs to *category_name*.

    Each element is a dict: {"description": str, "amount": float}
    """
    cid = get_category_id(category_name)
    rows = _fetch_all(
        """
        SELECT description, amount
        FROM obligation_details
        WHERE category_id = ?;
        """,
        (cid,),
    )
    return [{"description": desc, "amount": float(amt)} for desc, amt in rows]

# ---------------------------------------------------------------------------
# AUXILIARY / DISTRACTION TOOLS (not required for the minimal solution)
# ---------------------------------------------------------------------------

def get_yearly_purchase_obligation(year: str) -> float:
    """Return the unconditional purchase-obligation amount for a *specific* year.
    The special key 'total' is allowed.
    """
    value = _fetch_one(
        "SELECT amount FROM purchase_schedule WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No data for year {year!r}")
    return float(value)


def average_non_total_yearly_obligations() -> float:
    """Compute the arithmetic mean of the years 2017–2021 plus 'thereafter'."""
    rows = _fetch_all("SELECT amount FROM purchase_schedule WHERE year <> 'total';")
    vals = [r[0] for r in rows]
    if not vals:
        raise RuntimeError("Missing yearly rows for average computation.")
    return sum(vals) / len(vals)


def list_all_obligation_items() -> List[Tuple[str, str, float]]:
    """Return *(category_name, description, amount)* for **all** items in the DB.
    Useful for broad explorations yet contains more noise than necessary.
    """
    rows = _fetch_all(
        """
        SELECT oc.name, od.description, od.amount
        FROM obligation_details od
        JOIN obligation_categories oc ON oc.id = od.category_id
        ORDER BY oc.name;
        """
    )
    return [(cat, desc, float(amt)) for cat, desc, amt in rows]


# Optional convenience (this directly returns an aggregated value and could
# allow a one-hop answer; it exists mainly as a decoy – the reference plan
# will *not* use it so that multi-hop reasoning remains necessary.)

def get_total_for_category(category_name: str) -> float:
    """Return the sum of *amount* over all obligation items in *category_name*."""
    cid = get_category_id(category_name)
    value = _fetch_one(
        "SELECT SUM(amount) FROM obligation_details WHERE category_id = ?;", (cid,)
    )
    if value is None:
        return 0.0
    return float(value)
