"""
Augmented Toolset for synthetic_finance.db
=========================================
The database schema was expanded in the augmented generator.  Conse­quently, the
number of abstractions grew as well.  A (human) agent must chain these tools to
retrieve the required share-purchase prices and calculate the requested metric.
All functions are read-only wrappers – there is **no raw SQL surface**.

High-level usage philosophy
---------------------------
1. A caller first discovers the internal surrogate key (id) for the calendar
   year it is interested in via `find_year_id()` or by browsing the full list
   returned from `list_years()`.
2. It can inspect valid purchase-period codes with `list_period_codes()` and
   look up each period’s surrogate key via `get_period_id()`.
3. Given a `(year_id, period_id)` pair the caller may obtain the share price,
   traded volume or the entire record through dedicated helpers.  This
   two-stage lookup purposefully lengthens the reasoning chain compared with
   the non-augmented toolset.
4. Utility helpers such as `compute_average()` are provided so that arithmetic
   logic can still be expressed without reaching outside of the approved
   toolbox.

Aside from the core share-purchase helpers, we expose a couple of distraction
end-points (`get_expected_volatility`, `get_pension_expense`) that query the
noise tables created by the generator – they look tempting but are irrelevant
for answering the current question.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Any

_DB_PATH = "synthetic_finance.db"

###########################################################################
# Internal helpers – NOT exported
###########################################################################

def _get_connection(db_path: str = _DB_PATH):
    """Open the SQLite database in read-only mode to avoid accidental writes."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def _one(cur: sqlite3.Cursor) -> Any:
    row = cur.fetchone()
    if row is None:
        raise LookupError("Requested entity not found in database.")
    return row[0]

###########################################################################
# Public tools (core path)
###########################################################################

def list_years() -> List[int]:
    """Return all calendar years that exist in the `years` dimension table."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT year FROM years ORDER BY year;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def find_year_id(year: int) -> int:
    """Translate a calendar year (e.g. 2012) to its surrogate primary key."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT id FROM years WHERE year = ?;", (year,))
        return _one(cur)
    finally:
        conn.close()


def list_period_codes() -> List[Tuple[str, str]]:
    """Return a list of tuples (code, description) for every purchase period."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT code, description FROM purchase_periods ORDER BY code;"
        )
        return cur.fetchall()
    finally:
        conn.close()


def get_period_id(code: str) -> int:
    """Return the surrogate key for a purchase-period code such as 'H1'."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT id FROM purchase_periods WHERE code = ?;", (code,))
        return _one(cur)
    finally:
        conn.close()


def get_share_purchase_record(year_id: int, period_id: int) -> Dict[str, Any]:
    """Return a dictionary with the entire share-purchase row for the given keys.

    Returned keys: id, year_id, period_id, price, volume_mn, source
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT id, year_id, period_id, price, volume_mn, source
            FROM   share_purchases
            WHERE  year_id   = ?
              AND  period_id = ?;
            """,
            (year_id, period_id),
        )
        row = cur.fetchone()
        if row is None:
            raise LookupError("No share-purchase record for supplied composite key.")
        keys = [d[0] for d in cur.description]
        return dict(zip(keys, row))
    finally:
        conn.close()


def get_price_for_year_period(year_id: int, period_id: int) -> float:
    """Convenience wrapper that returns only the price."""
    rec = get_share_purchase_record(year_id, period_id)
    return rec["price"]

###########################################################################
# Public tools (utility & decoy)
###########################################################################

def compute_average(values: List[float]) -> float:
    """Return arithmetic mean of numeric values.  Raises on empty list."""
    if not values:
        raise ValueError("Cannot compute average of empty list.")
    return sum(values) / len(values)


def get_expected_volatility(year: int) -> float:
    """Return the expected stock-price volatility for `year` (decoy)."""
    conn = _get_connection()
    try:
        year_id = find_year_id(year)
        cur = conn.execute(
            "SELECT expected_vol FROM stock_volatility WHERE year_id = ?;", (year_id,)
        )
        return _one(cur)
    finally:
        conn.close()


def get_pension_expense(year: int) -> float:
    """Return the company pension expense in millions for `year` (decoy)."""
    conn = _get_connection()
    try:
        year_id = find_year_id(year)
        cur = conn.execute(
            "SELECT expense_mn FROM pension_expenses WHERE year_id = ?;", (year_id,)
        )
        return _one(cur)
    finally:
        conn.close()

###########################################################################
# Re-export public names
###########################################################################

__all__ = [
    # Core data-access helpers
    "list_years",
    "find_year_id",
    "list_period_codes",
    "get_period_id",
    "get_share_purchase_record",
    "get_price_for_year_period",
    # Utility
    "compute_average",
    # Decoys
    "get_expected_volatility",
    "get_pension_expense",
]