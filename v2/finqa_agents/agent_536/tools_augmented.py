"""tools_augmented.py
Extended toolset that operates on the augmented synthetic_finance.db schema.
All tools purposely hide SQL details and expose only business-level abstractions.
The answer to the target question can be obtained by combining:
    1. list_categories()  -> discover the exact wording of available roll-forward items
    2. get_amount_for_category(year, category_description) -> fetch numeric amount
    3. compute_percentage_change(start_value, end_value)  -> perform the math
Additional helper / distracting tools are provided to enlarge the action space.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Union

_DB_PATH = "synthetic_finance.db"  # default path used by all generators


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = _DB_PATH):
    """Return a read-only SQLite connection (auto-commits are irrelevant here)."""
    # We keep it simple – normal connection is fine because tests run locally.
    return sqlite3.connect(db_path)


def _get_category_id(cur: sqlite3.Cursor, description: str) -> int:
    cur.execute(
        "SELECT id FROM Category WHERE description = ?", (description,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{description}' not found in database.")
    return row[0]


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------


def list_categories() -> List[str]:
    """Return the list of all movement / balance categories known in the system."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT description FROM Category ORDER BY description ASC")
        return [row[0] for row in cur.fetchall()]


def get_amount_for_category(year: int, category_description: str) -> int:
    """Return the amount (in millions USD) booked for a given category in a given year.

    Parameters
    ----------
    year : int
        Fiscal year of interest.
    category_description : str
        Exact wording of the category (e.g., "balance at december 31").  Use
        list_categories() to discover available options.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cat_id = _get_category_id(cur, category_description)
        cur.execute(
            """
            SELECT amount FROM Movement
            WHERE year = ? AND category_id = ?
            """,
            (year, cat_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount recorded for category '{category_description}' in year {year}."
            )
        return row[0]


def get_all_movements_for_year(year: int) -> Dict[str, int]:
    """Return a mapping {category_description: amount, ...} for the supplied year.
    Useful but potentially distracting because it returns many categories.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT C.description, M.amount
            FROM Movement M
            JOIN Category C ON M.category_id = C.id
            WHERE M.year = ?
            """,
            (year,),
        )
        return {desc: amt for desc, amt in cur.fetchall()}


def get_year_commentary(year: int) -> str:
    """Return meta commentary for the given year (pure noise for our main task)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT commentary FROM YearMeta WHERE year = ?", (year,))
        row = cur.fetchone()
        return row[0] if row else ""


def compute_percentage_change(start_value: Union[int, float], end_value: Union[int, float]) -> str:
    """Return percentage change from start_value to end_value rounded to nearest integer."""
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero for percentage change calculation.")
    change = (end_value - start_value) / start_value * 100
    return f"{int(round(change))}%"


# Additional numeric helper – not needed for correct answer but may be tempting.

def compute_absolute_change(start_value: Union[int, float], end_value: Union[int, float]) -> int:
    """Return simple difference end_value - start_value (millions USD)."""
    return int(end_value - start_value)
