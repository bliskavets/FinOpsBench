#!/usr/bin/env python
"""
Step 6 – Extended toolset for the *augmented* finance database
=============================================================
The database schema is produced by `synthetic_db_generator_augmented.py` and
consists (relevant for the task) of the two tables

    categories(id, name, description)
    quarterly_adjustments(id, year, quarter, category_id, amount)

Agents are **not** granted raw SQL access.  Instead they must rely on the
functions below.  Compared to the minimal tool-set created in *Step 3*, we add
more granular functions so that retrieving the final answer requires several
function invocations (≥ 4 hops in the reference plan).

Key design ideas
----------------
1.  *Discovery* – `list_adjustment_categories()` lets the agent see what
    categories exist.  Noise categories are included.
2.  *Validation* – `get_available_years_for_category()` tells the agent which
    fiscal years hold data for a chosen category.
3.  *Fine-grained access* – `get_quarterly_adjustment()` exposes a **single**
    quarterly value.  Therefore one needs four calls (Q1–Q4) and an explicit
    summation step to obtain the annual number.
4.  *Distraction* – a helper around an **irrelevant** table
    `get_currency_rate()` is exported as well.  It is functional but unrelated
    to the asked question and may lure naïve agents onto the wrong path.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Union

# ---------------------------------------------------------------------------
# Internal helpers – stateless connection factory
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _get_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found at '{_DB_PATH.resolve()}'. Run the "
            "database generator first."
        )
    # `check_same_thread=False` so that these helpers stay usable in threaded
    # environments typical for some agent frameworks.
    return sqlite3.connect(str(_DB_PATH), check_same_thread=False)


# ---------------------------------------------------------------------------
# Tool 1 – discover which adjustment categories exist
# ---------------------------------------------------------------------------

def list_adjustment_categories() -> List[str]:
    """Return an alphabetically sorted list of *all* category names."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM categories ORDER BY name ASC;")
        return [row[0] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Tool 2 – check which fiscal years are present for a category
# ---------------------------------------------------------------------------

def get_available_years_for_category(category_name: str) -> List[int]:
    """Return a sorted list of years for which *any* data exists for the category.

    If the category name does not exist, an empty list is returned.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT qa.year
              FROM quarterly_adjustments AS qa
              JOIN categories AS c ON c.id = qa.category_id
             WHERE c.name = ?
          GROUP BY qa.year
             ORDER BY qa.year ASC;
            """,
            (category_name,),
        )
        return [int(r[0]) for r in cur.fetchall()]


# ---------------------------------------------------------------------------
# Tool 3 – fetch a **single** quarterly adjustment amount
# ---------------------------------------------------------------------------

def get_quarterly_adjustment(year: int, category_name: str, quarter: int) -> Optional[float]:
    """Return the numeric adjustment for (year, quarter, category).

    If no record exists, `None` is returned.  `quarter` must be 1–4 inclusive.
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("quarter must be an integer between 1 and 4 inclusive.")

    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT qa.amount
              FROM quarterly_adjustments AS qa
              JOIN categories AS c ON c.id = qa.category_id
             WHERE qa.year = ? AND qa.quarter = ? AND c.name = ?;
            """,
            (year, quarter, category_name),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Distraction Tool – unrelated to the final answer
# ---------------------------------------------------------------------------

def get_currency_rate(day: str, currency: str) -> Union[float, None]:
    """Return the (fake) FX rate for a currency on a given day.

    Note: the `currency_rates` table is intentionally left almost empty by the
    database generator, therefore most calls will return `None`.  This helper
    is *irrelevant* for the question at hand and exists to introduce a
    potential dead-end for unwary agents.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT rate FROM currency_rates WHERE day = ? AND currency = ?;",
            (day, currency.upper()),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Public export list
# ---------------------------------------------------------------------------
__all__ = [
    "list_adjustment_categories",
    "get_available_years_for_category",
    "get_quarterly_adjustment",
    "get_currency_rate",  # distraction tool
]