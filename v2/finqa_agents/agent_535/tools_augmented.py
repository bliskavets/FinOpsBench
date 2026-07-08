"""tools_augmented.py

Extended abstraction layer for the *augmented* SQLite database created by
`synthetic_db_generator_augmented.py`.

The database schema is now normalised into three tables:
    plan_types(id, plan_name)
    contribution_categories(id, category_name)
    plan_financials(year, plan_type_id, category_id, country, amount)

Instead of giving an agent raw SQL access, we expose a set of narrowly scoped
helper functions.  Solving the benchmark question now requires **multiple**
tool invocations:

1. Resolve the *plan* ("Savings Plan") to its `plan_type_id`.
2. Resolve each *category* ("Discretionary Company Contribution" and
   "Participant Forfeitures") to their `category_id`s.
3. Fetch the numeric amounts for the domestic plan in 2018 via
   `get_amount_by_ids`.
4. Perform a simple arithmetic subtraction in user-land logic.

The module additionally offers a few distraction / exploratory helpers that
are **not** required for the correct solution but increase the search space
for an LLM agent.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Configuration – honour an env var so that evaluation harnesses can relocate
# the DB file if desired.
# ---------------------------------------------------------------------------

_DB_PATH_DEFAULT = Path(os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db"))


# ---------------------------------------------------------------------------
# Internal utility helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _db_connect(db_path: Optional[Path] = None):
    db_path = db_path or _DB_PATH_DEFAULT
    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"SQLite file not found at '{db_path}'. Did you run the DB generator?"
        )
    return sqlite3.connect(db_path)


def _fetch_single_value(query: str, params: tuple, db_path: Optional[Path] = None):
    """Run *query* expecting exactly **one** row/column; return that value.
    Raise `ValueError` if no row is found so that caller-side logic remains
    straightforward (no `None` checks required).
    """

    with _db_connect(db_path) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()

    if row is None:
        raise ValueError("Requested data unavailable for the given parameters")
    return row[0]


# ---------------------------------------------------------------------------
# Public tool functions – the actual interface an agent can invoke.
# ---------------------------------------------------------------------------

def find_plan_type_id(plan_name: str) -> int:
    """Return the integer `id` corresponding to *plan_name* as stored in
    `plan_types`.  Example: `"Savings Plan" → 1`.
    """

    query = "SELECT id FROM plan_types WHERE plan_name = ?;"
    return int(_fetch_single_value(query, (plan_name,)))


def find_category_id(category_name: str) -> int:
    """Return the integer `id` corresponding to *category_name* as stored in
    `contribution_categories`.  Example: `"Discretionary Company Contribution" → 1`.
    """

    query = "SELECT id FROM contribution_categories WHERE category_name = ?;"
    return int(_fetch_single_value(query, (category_name,)))


def get_amount_by_ids(
    year: int,
    plan_type_id: int,
    category_id: int,
    country: str = "domestic",
) -> float:
    """Return the numeric *amount* (in millions) for the given composite key.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2018).
    plan_type_id : int
        ID obtained from `find_plan_type_id`.
    category_id : int
        ID obtained from `find_category_id`.
    country : str, default "domestic"
        Country label stored in the database.
    """

    query = (
        "SELECT amount FROM plan_financials "
        "WHERE year = ? AND plan_type_id = ? AND category_id = ? AND country = ?;"
    )
    return float(_fetch_single_value(query, (year, plan_type_id, category_id, country)))


# ---------------------------------------------------------------------------
# Supplementary / distraction helpers – *not* essential for the benchmark.
# ---------------------------------------------------------------------------

def list_all_countries() -> List[str]:
    """Return a sorted list of distinct country labels found in `plan_financials`."""

    query = "SELECT DISTINCT country FROM plan_financials ORDER BY country;"
    with _db_connect() as conn:
        rows = conn.execute(query).fetchall()
    return [str(r[0]) for r in rows]


def list_years_for_plan(plan_name: str) -> List[int]:
    """Return available years for a given *plan_name* irrespective of category.
    Helpful for exploratory agents; *not* needed for the correct answer.
    """

    plan_id = find_plan_type_id(plan_name)
    query = "SELECT DISTINCT year FROM plan_financials WHERE plan_type_id = ? ORDER BY year;"
    with _db_connect() as conn:
        rows = conn.execute(query, (plan_id,)).fetchall()
    return [int(r[0]) for r in rows]


# ---------------------------------------------------------------------------
# Re-export list for automatic tool ingestion systems.
# ---------------------------------------------------------------------------

__all__ = [
    "find_plan_type_id",
    "find_category_id",
    "get_amount_by_ids",
    "list_all_countries",  # distraction
    "list_years_for_plan",  # distraction
]
