"""tools_augmented.py

Augmented tool-set for the WestRock acquisition synthetic environment.
These tools sit on top of the *augmented* SQLite schema created by
`synthetic_db_generator_augmented.py` and purposely expose information in
small, composable chunks so that multi-hop reasoning is required.

All monetary figures are expressed in *millions of U.S. dollars*.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Internal helpers                                                           |
# ---------------------------------------------------------------------------
_DB_FILE = Path("synthetic_finance.db").resolve()


def _one_value(sql: str, params: tuple) -> Optional[float]:
    """Run *sql* expecting at most one row/one column and return the value.
    Returns None if the query produces no rows.
    """
    with sqlite3.connect(str(_DB_FILE)) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        return None if row is None else row[0]


def _many_rows(sql: str, params: tuple = ()) -> List[tuple]:
    with sqlite3.connect(str(_DB_FILE)) as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
#                         ───  DOMAIN-LEVEL TOOLS  ───                       |
# ---------------------------------------------------------------------------

def list_acquisitions() -> List[str]:
    """Return a list with the *names* of every acquisition in the DB.
    This is mostly a convenience tool (and a distraction for our specific
    question).
    """
    rows = _many_rows("SELECT name FROM acquisitions ORDER BY name;")
    return [r[0] for r in rows]


def get_acquisition_segment(acquisition_name: str) -> str:
    """Return the reporting *segment* for *acquisition_name* (distraction)."""
    result = _one_value(
        "SELECT segment FROM acquisitions WHERE name = ?;", (acquisition_name,)
    )
    if result is None:
        raise ValueError(f"Unknown acquisition: {acquisition_name}")
    return str(result)


def get_purchase_price(acquisition_name: str) -> float:
    """Return the *total purchase price* for the specified acquisition."""
    result = _one_value(
        "SELECT purchase_price FROM acquisitions WHERE name = ?;",
        (acquisition_name,),
    )
    if result is None:
        raise ValueError(f"Unknown acquisition: {acquisition_name}")
    return float(result)


def get_intangible_category_names() -> List[str]:
    """Return a list of *category names* that are flagged as intangible.

    Example:
        >>> get_intangible_category_names()
        ['goodwill', 'customer_relationship_intangibles', ...]
    """
    rows = _many_rows(
        "SELECT name FROM allocation_categories WHERE is_intangible = 1 ORDER BY name;"
    )
    return [r[0] for r in rows]


def get_allocation_for_acquisition_category(
    acquisition_name: str, category_name: str
) -> float:
    """Return the *amount* (in millions) allocated to *category_name* for the
    specified *acquisition_name*.

    Returns 0.0 if the acquisition has **no** allocation for that category –
    this design choice saves the caller from handling None/NULL directly.
    """
    sql = (
        """
        SELECT aa.amount
          FROM acquisition_allocations AS aa
          JOIN acquisitions           AS a  ON a.id  = aa.acquisition_id
          JOIN allocation_categories  AS c  ON c.id  = aa.category_id
         WHERE a.name  = ?
           AND c.name  = ?;
        """
    )
    result = _one_value(sql, (acquisition_name, category_name))
    return 0.0 if result is None else float(result)


def sum_allocations_for_categories(acquisition_name: str, category_names: List[str]) -> float:
    """Return the *sum* of the allocations for *category_names* for the
    specified acquisition.  This is a light helper that still requires callers
    to obtain the category list first (thus keeping at least a two-hop path).
    """
    total = 0.0
    for cat in category_names:
        total += get_allocation_for_acquisition_category(acquisition_name, cat)
    return total


# ---------------------------------------------------------------------------
# Additional irrelevant / noisy tools                                        |
# ---------------------------------------------------------------------------

def get_total_tangible_allocations(acquisition_name: str) -> float:
    """Return the *aggregate* of allocations that are *not* intangible.
    This is a red herring for the current question.
    """
    sql = (
        """
        SELECT COALESCE(SUM(aa.amount), 0.0)
          FROM acquisition_allocations AS aa
          JOIN acquisitions          AS a ON a.id = aa.acquisition_id
          JOIN allocation_categories AS c ON c.id = aa.category_id
         WHERE a.name = ?
           AND c.is_intangible = 0;
        """
    )
    return float(_one_value(sql, (acquisition_name,)) or 0.0)
