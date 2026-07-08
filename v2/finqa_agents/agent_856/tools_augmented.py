"""tools_augmented.py – high-level helper API for the *augmented* Entergy DB
=======================================================================
Every helper in this file is a *tool* that an LLM agent may call.  They hide
SQL details and expose small, composable pieces of information so that the
agent must chain several calls to obtain the final answer.

Design goals
------------
1.  Multi-hop reasoning: information is purposefully split (e.g., one must
    obtain an `item_id` before retrieving the variance amount).
2.  Noise / traps: a few tools surface irrelevant facts (operating income,
    random variance windows…) that can lead a poorly-designed agent astray.
3.  Human-readable names & docstrings: each tool is self-describing for an
    autonomous agent.

NOTE: The database is created by *synthetic_db_generator_augmented.py* and
uses `synthetic_finance.db` by default.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Optional, Dict

# ---------------------------------------------------------------------------
# DB connection helper
# ---------------------------------------------------------------------------
_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _connect(db_path: Optional[str] = None):
    """Return a context-managed SQLite connection to the synthetic DB."""
    return sqlite3.connect(db_path or _DEFAULT_DB_PATH)

# ---------------------------------------------------------------------------
#   Yearly net-revenue helpers
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of years for which *net revenue* is stored."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM net_revenue_year ORDER BY year")
        return [row[0] for row in cur.fetchall()]


def get_net_revenue(year: int) -> float:
    """Return the net revenue (millions USD) for *year*."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT net_revenue FROM net_revenue_year WHERE year = ?", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net-revenue data for year {year}.")
        return row[0]


def compute_net_revenue_change(from_year: int, to_year: int) -> float:
    """Return *to_year – from_year* net-revenue delta (millions USD)."""
    return get_net_revenue(to_year) - get_net_revenue(from_year)

# ---------------------------------------------------------------------------
#   Variance category / item discovery helpers
# ---------------------------------------------------------------------------

def list_variance_categories() -> List[str]:
    """Return all variance *category* names (noise + useful)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT category_name FROM variance_category ORDER BY category_name")
        return [row[0] for row in cur.fetchall()]


def list_items_in_category(category_name: str) -> List[str]:
    """Given a *category*, list the item names inside it (alphabetical order)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT vi.item_name
            FROM variance_item vi
            JOIN variance_category vc ON vc.category_id = vi.category_id
            WHERE vc.category_name = ?
            ORDER BY vi.item_name
            """,
            (category_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_item_id(item_name: str) -> int:
    """Return the internal *item_id* for a human-readable variance *item_name*."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT item_id FROM variance_item WHERE item_name = ?", (item_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown variance item '{item_name}'.")
        return row[0]

# ---------------------------------------------------------------------------
#   Variance value helpers (multi-hop: requires item_id)
# ---------------------------------------------------------------------------

def get_variance_amount(item_id: int, from_year: int, to_year: int) -> float:
    """Return the variance *amount* (millions) for a specific *item_id* between two years."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM variance_value
            WHERE item_id = ? AND from_year = ? AND to_year = ?
            """,
            (item_id, from_year, to_year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No variance value for item_id={item_id} between {from_year}->{to_year}."
            )
        return row[0]


def list_items_with_variance_window(from_year: int, to_year: int) -> List[str]:
    """Return names of all variance items that have a value recorded for the *from_year→to_year* window."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT vi.item_name
            FROM variance_value vv
            JOIN variance_item vi ON vi.item_id = vv.item_id
            WHERE vv.from_year = ? AND vv.to_year = ?
            ORDER BY vi.item_name
            """,
            (from_year, to_year),
        )
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
#   Distraction helpers (not needed for the correct answer)
# ---------------------------------------------------------------------------

def get_operating_income(year: int) -> float:
    """Return *operating income* (millions) for *year* (irrelevant to net-revenue question)."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT operating_income FROM operating_income_year WHERE year = ?", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Operating income for year {year} not found.")
        return row[0]


def compute_operating_income_change(from_year: int, to_year: int) -> float:
    """Return *to_year – from_year* operating-income delta (noise)."""
    return get_operating_income(to_year) - get_operating_income(from_year)
