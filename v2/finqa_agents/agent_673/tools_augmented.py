"""tools_augmented.py – Expanded set of abstractions on top of the *augmented* finance
SQLite database created by `synthetic_db_generator_augmented.py`.

The goal of this module is two-fold:
1. Provide **just enough** functionality for a skillful agent to compute the
   growth rate of the balance of lending commitments *held for investment*
   between 2017 and 2018.
2. Add several ancillary / potentially distracting tools so that naïve agents
   have a longer search space, increasing the difficulty level of the
   environment.

All access to the underlying DB is wrapped in carefully curated helper
functions.  Direct SQL queries are *not* exposed to the agent.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Dict, Tuple

# ---------------------------------------------------------------------------
# Constants & helpers
# ---------------------------------------------------------------------------

# Path to the SQLite DB file.  Can be overridden in tests via FINANCE_DB_PATH
DB_PATH: str = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_ro_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection (raises if DB absent)."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Core tools that an agent *should* use
# ---------------------------------------------------------------------------

def list_categories_by_classification(classification: str) -> List[str]:
    """Return all category names that belong to a given *classification*.

    Example:
        >>> list_categories_by_classification("lending commitments")
        ["held for investment", "held for sale", "at fair value"]
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT name
              FROM categories
             WHERE lower(classification) = lower(?)
            ORDER BY name COLLATE NOCASE;
            """,
            (classification,),
        )
        rows = [r[0] for r in cur.fetchall()]
    return rows


def get_yearly_balance(category_name: str, fiscal_year: int) -> int:
    """Return the *amount_millions* for *category_name* in *fiscal_year*.

    Raises ValueError if the (category, year) pair does not exist.
    """
    with _get_ro_connection() as conn:
        cur = conn.execute(
            """
            SELECT y.amount_millions
              FROM yearly_balances y
              JOIN categories c ON c.id = y.category_id
             WHERE lower(c.name)  = lower(?)
               AND y.fiscal_year = ?;
            """,
            (category_name, fiscal_year),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No balance found for '{category_name}' in {fiscal_year}.")
    return int(row[0])


def compute_percentage_change(current_amount: int, previous_amount: int, decimals: int = 1) -> str:
    """Compute the percentage change from *previous* ➞ *current*.

    The result is rounded to *decimals* decimal places and returned as a string
    with a trailing percent sign, ready for direct inclusion in an answer.
    """
    if previous_amount == 0:
        raise ZeroDivisionError("previous_amount cannot be zero when computing growth rate")

    pct = (current_amount - previous_amount) / previous_amount * 100.0
    pct_rounded = round(pct, decimals)
    # Sanitize -0.0 → 0.0 so the sign doesn’t confuse graders.
    if pct_rounded == 0:
        pct_rounded = abs(pct_rounded)
    return f"{pct_rounded}%"


# ---------------------------------------------------------------------------
# Supplementary / distractor tools (may or may not help solve the task)
# ---------------------------------------------------------------------------

def get_business_segments_for_category(category_name: str) -> List[str]:
    """Return a list of business segments associated with *category_name*.

    Purely informational; not required for the core computation.
    """
    sql = """
        SELECT bs.name
          FROM business_segments bs
          JOIN category_segment_map m ON m.segment_id = bs.id
          JOIN categories c            ON c.id        = m.category_id
         WHERE lower(c.name) = lower(?)
         ORDER BY bs.name COLLATE NOCASE;
    """
    with _get_ro_connection() as conn:
        segments = [row[0] for row in conn.execute(sql, (category_name,))]
    return segments


def get_years_with_balances(category_name: str) -> List[int]:
    """Return an ordered list of *fiscal_year* values where we have balances
    for *category_name*.  Helps agents discover what years are available.
    """
    sql = """
        SELECT y.fiscal_year
          FROM yearly_balances y
          JOIN categories c ON c.id = y.category_id
         WHERE lower(c.name) = lower(?)
         ORDER BY y.fiscal_year;
    """
    with _get_ro_connection() as conn:
        years = [row[0] for row in conn.execute(sql, (category_name,))]
    return years


def get_all_yearly_balances(category_name: str) -> Dict[int, int]:
    """Return a mapping {year: amount_millions} for all years of *category_name*.

    This can be used by agents that prefer to fetch all data first and then
    post-process locally.
    """
    sql = """
        SELECT y.fiscal_year, y.amount_millions
          FROM yearly_balances y
          JOIN categories c ON c.id = y.category_id
         WHERE lower(c.name) = lower(?)
         ORDER BY y.fiscal_year;
    """
    with _get_ro_connection() as conn:
        data: Dict[int, int] = {int(year): int(amount) for year, amount in conn.execute(sql, (category_name,))}
    return data
