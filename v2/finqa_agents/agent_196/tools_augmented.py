"""
Augmented tool layer for the synthetic finance environment
=========================================================
These helper functions wrap read-only access to the SQLite database produced by
``synthetic_db_generator_augmented.py``.  The goal of this layer is twofold:

1. Supply everything an agent *needs* to solve the task (compute the total
   expected benefit payment for a given year label).
2. Provide a richer – and potentially misleading – set of capabilities so that
   the correct reasoning chain is less obvious.

The ground-truth information is stored across three inter-related tables:
    benefit_years(id, label)
    benefit_categories(id, name)
    benefit_payments(year_id, category_id, amount)

The tools below intentionally expose intermediate look-ups (year → id,
category → id, etc.) rather than a single high-level "give me the amount"
function so that answering the question requires several hops.

Additional, entirely *irrelevant* helper calls around the ESPP sales table are
also exported to serve as decoys.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Any

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (not to be listed in __all__)                              #
###############################################################################

def _fetchall(query: str, params: tuple | list = ()) -> List[sqlite3.Row]:
    """Execute a SELECT and return the rows as value tuples."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Core, task-relevant tools                                                   #
###############################################################################

def list_year_labels() -> List[str]:
    """Return every year label present in the *benefit_years* table

    Example: ["2003", "2004", "2005", ..., "2010-2014", "total"]
    """
    rows = _fetchall("SELECT label FROM benefit_years ORDER BY label;")
    return [row["label"] for row in rows]


def get_year_id(year_label: str) -> int:
    """Translate a human-readable *year_label* (e.g. "2007") into its integer
    primary-key id as used internally by the database.

    Raises
    ------
    ValueError if the label does not exist.
    """
    rows = _fetchall("SELECT id FROM benefit_years WHERE label = ?;", (year_label,))
    if not rows:
        raise ValueError(f"Unknown year label: {year_label}")
    return int(rows[0]["id"])


def list_benefit_categories() -> List[str]:
    """Return *all* benefit category names stored in the database (including
    distracting, irrelevant ones).

    Example: ["bonus", "medical", "other_postretirement", "pension", "termination"]
    """
    rows = _fetchall("SELECT name FROM benefit_categories ORDER BY name;")
    return [row["name"] for row in rows]


def get_category_id(category_name: str) -> int:
    """Translate a *category_name* into the corresponding primary-key id.

    Raises ValueError if the category is not found."""
    rows = _fetchall(
        "SELECT id FROM benefit_categories WHERE name = ?;", (category_name,)
    )
    if not rows:
        raise ValueError(f"Unknown category name: {category_name}")
    return int(rows[0]["id"])


def list_categories_for_year(year_label: str) -> List[str]:
    """Return the names of benefit categories that have recorded payments for
    the supplied *year_label*.

    This is handy when the user does not know which categories are relevant
    for a specific year and wishes to iterate dynamically.
    """
    rows = _fetchall(
        """
        SELECT bc.name
          FROM benefit_payments bp
          JOIN benefit_years      by ON bp.year_id = by.id
          JOIN benefit_categories bc ON bp.category_id = bc.id
         WHERE by.label = ?
         ORDER BY bc.name;
        """,
        (year_label,),
    )
    return [row["name"] for row in rows]


def get_payment_amount_by_ids(year_id: int, category_id: int) -> int:
    """Return the numeric payment *amount* given the foreign-key ids.

    If no such (year_id, category_id) combination exists, **0** is returned.
    """
    rows = _fetchall(
        "SELECT amount FROM benefit_payments WHERE year_id = ? AND category_id = ?;",
        (year_id, category_id),
    )
    return int(rows[0]["amount"]) if rows else 0

###############################################################################
# Distracting ESPP-related tools                                              #
###############################################################################

def list_espp_years() -> List[int]:
    """Return the list of years for which ESPP sales data is stored."""
    rows = _fetchall("SELECT year FROM espp_sales ORDER BY year;")
    return [int(row["year"]) for row in rows]


def get_espp_sales(year: int) -> Dict[str, Any]:
    """Retrieve ESPP sales statistics for a particular calendar *year*.

    Returns a JSON-serialisable dict with keys:
        shares_sold        – int
        avg_discount_price – float
    If the year is not present, an empty dict is returned.
    """
    rows = _fetchall(
        "SELECT shares_sold, avg_discount_price FROM espp_sales WHERE year = ?;",
        (year,),
    )
    if not rows:
        return {}
    row = rows[0]
    return {
        "shares_sold": int(row["shares_sold"]),
        "avg_discount_price": float(row["avg_discount_price"]),
    }

###############################################################################
# Public export list                                                         #
###############################################################################
__all__ = [
    # Core tools
    "list_year_labels",
    "get_year_id",
    "list_benefit_categories",
    "get_category_id",
    "list_categories_for_year",
    "get_payment_amount_by_ids",
    # Distractors
    "list_espp_years",
    "get_espp_sales",
]