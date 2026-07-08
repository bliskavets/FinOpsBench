"""tools_augmented.py

High-level, task-oriented helper functions built on top of the *augmented* synthetic
finance database (synthetic_finance.db).

The module purposefully exposes several granular utilities so that an agent has
 to chain multiple tool invocations in order to compute the final answer.
Some functions are *distractors* (they are unrelated to the correct solution)
while others are essential.  Nothing here gives away the final answer directly.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not intended to be called by the agent directly)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the finance DB."""
    # Using uri mode so that we can open in read-only; if it fails, fall back
    try:
        return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Core tools potentially useful for the question
# ---------------------------------------------------------------------------

def list_allowance_type_codes() -> List[str]:
    """Return the set of allowance *codes* that exist in the DB (e.g. "BAD_DEBT")."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code FROM allowance_type ORDER BY code ASC;")
        return [row[0] for row in cur.fetchall()]


def get_type_id(code: str) -> int:
    """Given an allowance *code*, return its internal numeric id."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM allowance_type WHERE code = ?;", (code,))
        res = cur.fetchone()
        if res is None:
            raise ValueError(f"Unknown allowance code '{code}'.")
        return res[0]


def list_fiscal_years_for_type(type_id: int, descending: bool = True) -> List[int]:
    """Return all fiscal years that have a balance entry for the specified type."""
    order = "DESC" if descending else "ASC"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT fiscal_year FROM allowance_balance WHERE type_id = ? ORDER BY fiscal_year {order};",
            (type_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_allowance_balance(type_id: int, year: int) -> int:
    """Return the allowance balance (in thousands) for the given type/year pair."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT balance_thousand FROM allowance_balance WHERE type_id = ? AND fiscal_year = ?;",
            (type_id, year),
        )
        res = cur.fetchone()
        if res is None:
            raise ValueError(f"No balance found for type_id={type_id} and year={year}.")
        return res[0]


def compute_average(values: List[int]) -> int:
    """Compute the arithmetic mean of *values* and round to nearest integer."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return int(round(sum(values) / len(values)))

# ---------------------------------------------------------------------------
# Supplementary / distractor tools
# ---------------------------------------------------------------------------


def get_total_revenue(year: int) -> int:
    """Return the total revenue (in millions) for a given year. (Distractor)"""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT revenue_million FROM revenue_by_year WHERE fiscal_year = ?;",
            (year,),
        )
        res = cur.fetchone()
        if res is None:
            raise ValueError(f"No revenue data for year {year}.")
        return res[0]


def get_total_expense(year: int) -> int:
    """Return the total expense (in millions) for a given year. (Distractor)"""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT expense_million FROM expense_by_year WHERE fiscal_year = ?;",
            (year,),
        )
        res = cur.fetchone()
        if res is None:
            raise ValueError(f"No expense data for year {year}.")
        return res[0]


def search_allowance_types_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Return (id, code) pairs whose *description* contains the provided keyword.
    Mostly a distractor: for the target question, searching by keyword is unnecessary."""
    like = f"%{keyword.lower()}%"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, code
              FROM allowance_type
             WHERE LOWER(description) LIKE ?
            ORDER BY code ASC;
            """,
            (like,),
        )
        return cur.fetchall()