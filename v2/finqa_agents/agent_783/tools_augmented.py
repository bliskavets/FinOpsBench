"""tools_augmented.py – Augmented toolset that interfaces with the augmented
synthetic_finance.db produced by synthetic_db_generator_augmented.py.

The tools are intentionally designed so that solving the target question takes
multiple hops:
  1. Discover which investment holding *categories* are considered liquid.
  2. Retrieve the amounts for those categories for the target reporting date.
  3. Obtain tangible book value for the same date (from another table).
  4. Calculate the percentage.

Several auxiliary / distractor tools are additionally provided so that an agent
must decide which to invoke.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # default location used by the generators

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed via __all__)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[tuple]:
    """Run a SELECT and return all rows (simple wrapper to keep code DRY)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Union[tuple, None]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
# PUBLIC TOOLING – these are the functions that an agent can call.
# ---------------------------------------------------------------------------

def list_all_investment_categories() -> List[str]:
    """Return *all* distinct investment holding categories present in the DB."""
    rows = _fetchall("SELECT DISTINCT category FROM investment_holdings")
    return [r[0] for r in rows]


def list_liquid_categories() -> List[str]:
    """Return categories whose "is_liquid" attribute equals 1 in holding_attributes."""
    rows = _fetchall(
        "SELECT category FROM holding_attributes WHERE is_liquid = 1"
    )
    return [r[0] for r in rows]


def list_non_liquid_categories() -> List[str]:
    """Return categories that are *not* considered liquid (is_liquid = 0)."""
    rows = _fetchall(
        "SELECT category FROM holding_attributes WHERE is_liquid = 0"
    )
    return [r[0] for r in rows]


def get_investment_amount(period_date: str, category: str) -> float:
    """Retrieve the amount for a single investment category on a given date.

    Raises ValueError if the (date, category) pair does not exist.
    """
    row = _fetchone(
        """
        SELECT amount
        FROM investment_holdings
        WHERE period_date = ? AND category = ?
        LIMIT 1
        """,
        (period_date, category),
    )
    if row is None:
        raise ValueError(
            f"No investment amount found for category '{category}' on {period_date}."
        )
    return float(row[0])


def get_tangible_book_value(period_date: str) -> float:
    """Return tangible book value for the supplied date (from balance_sheet)."""
    row = _fetchone(
        """
        SELECT amount
        FROM balance_sheet
        WHERE period_date = ? AND item = 'tangible_book_value'
        LIMIT 1
        """,
        (period_date,),
    )
    if row is None:
        raise ValueError(f"Tangible book value for {period_date} not found.")
    return float(row[0])


def get_balance_sheet_item(period_date: str, item: str) -> float:
    """Generic retrieval for *any* balance_sheet item (e.g., total_assets)."""
    row = _fetchone(
        "SELECT amount FROM balance_sheet WHERE period_date = ? AND item = ? LIMIT 1",
        (period_date, item),
    )
    if row is None:
        raise ValueError(f"Item '{item}' not found for {period_date}.")
    return float(row[0])


def sum_investment_categories(period_date: str, categories: List[str]) -> float:
    """Return the sum of amounts for the provided categories on the date."""
    total = 0.0
    for cat in categories:
        total += get_investment_amount(period_date, cat)
    return total


def calculate_percentage(part: float, whole: float) -> int:
    """Return rounded integer percentage (standard formula)."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    return round((part / whole) * 100)

# ---------------------------------------------------------------------------
# __all__ – controls what gets imported via "from tools_augmented import *"
# ---------------------------------------------------------------------------

__all__ = [
    "list_all_investment_categories",
    "list_liquid_categories",
    "list_non_liquid_categories",
    "get_investment_amount",
    "get_tangible_book_value",
    "get_balance_sheet_item",
    "sum_investment_categories",
    "calculate_percentage",
]