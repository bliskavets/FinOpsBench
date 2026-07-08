"""tools_augmented.py
A richer toolkit built on top of the augmented synthetic_finance.db.
The goal is to expose several narrowly-scoped helper functions that, when
combined, allow an agent to retrieve specific financial figures and perform
numeric operations such as averaging.

Only a subset of these tools is actually required to answer the current
question; the remainder are included to increase the search space and make
the environment more challenging.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default name used by the DB generator

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB."""
    # SQLite does not have an explicit read-only mode without URI, but the DB is
    # local and immutable after generation, so a normal connection is fine.
    return sqlite3.connect(DB_PATH)


def _single_val(query: str, params: Tuple) -> Optional[float]:
    """Run a query that is expected to return a single numeric value."""
    conn = _get_connection()
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools (exported in __all__)
# ---------------------------------------------------------------------------

def resolve_item_name_to_id(item_name: str) -> int:
    """Return the internal item_id corresponding to a given financial-statement item name.

    Example:
        resolve_item_name_to_id("Short-term borrowings") -> 4 (deterministic but
        implementation detail). The value can then be reused in other tools
        that expect an item_id instead of a plain text name.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT item_id FROM items WHERE LOWER(name) = LOWER(?);", (item_name,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Item name '{item_name}' not found in DB.")
        return int(row[0])
    finally:
        conn.close()


def list_years_with_data_for_item(item_id: int) -> List[int]:
    """Return a sorted list of years for which we have recorded data for the given item_id."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT DISTINCT year FROM yearly_figures WHERE item_id = ? ORDER BY year;",
            (item_id,),
        )
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def fetch_amount_for_item_year(item_id: int, year: int) -> float:
    """Return the numeric amount for a specific item/year combination.

    Raises ValueError if the entry does not exist or if it is not unique.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT amount FROM yearly_figures WHERE item_id = ? AND year = ?;",
            (item_id, year),
        )
        rows = cur.fetchall()
        if len(rows) != 1:
            raise ValueError(
                f"Expected exactly 1 row for item_id={item_id}, year={year}, found {len(rows)}."
            )
        return float(rows[0][0])
    finally:
        conn.close()


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of a list of floats rounded to two decimal places."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    avg = sum(values) / len(values)
    return round(avg, 2)


# ---------------------- Distractor / Irrelevant Tools ----------------------

def get_total_debt_for_year(year: int) -> float:
    """Convenience helper returning *total debt* for a given year.

    Not required for the current question but could be useful in other tasks.
    """
    item_id = resolve_item_name_to_id("Total debt")
    return fetch_amount_for_item_year(item_id, year)


def get_random_financial_quote() -> str:
    """Return a random motivational finance quote (static cycle to ensure determinism)."""
    quotes = [
        "Price is what you pay. Value is what you get. – Warren Buffett",
        "Know what you own, and know why you own it. – Peter Lynch",
        "In investing, what is comfortable is rarely profitable. – Robert Arnott",
    ]
    # Simple deterministic pick to avoid external randomness
    return quotes[0]


__all__ = [
    # Core tools required to answer the question
    "resolve_item_name_to_id",
    "list_years_with_data_for_item",
    "fetch_amount_for_item_year",
    "compute_average",
    # Extras / distractors
    "get_total_debt_for_year",
    "get_random_financial_quote",
]