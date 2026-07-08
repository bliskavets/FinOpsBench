"""tools_augmented.py
A richer, slightly more confusing tool-set that wraps the augmented
`synthetic_finance.db` created in the previous step.  Each tool hides all SQL
and exposes a narrow, human-readable API that an LLM agent can call.  Some
functions are essential for answering the question (e.g. fetching the Ending
Balance for a given year) while others are merely ancillary.
"""

from __future__ import annotations

import sqlite3
from statistics import mean
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a *new* connection object (caller does not need to close)."""
    return sqlite3.connect(DB_PATH)


def _get_fiscal_year_id(conn: sqlite3.Connection, year: int) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year} not present in DB")
    return row[0]


def _get_category_id(conn: sqlite3.Connection, code: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM balance_categories WHERE code = ?;", (code,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Balance category '{code}' not recognised")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools (available to the agent)
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return **all** fiscal years present in the database (sorted)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM fiscal_years ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def list_balance_categories() -> List[Tuple[str, str]]:
    """Return tuples of (code, description) for every balance category."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT code, description FROM balance_categories ORDER BY code;")
        return cur.fetchall()


def get_category_code_by_keyword(description_keyword: str) -> str:
    """Find the *first* category whose description contains the keyword (case-insensitive)."""
    keyword = description_keyword.lower()
    for code, desc in list_balance_categories():
        if keyword in desc.lower():
            return code
    raise ValueError(f"No category description matching '{description_keyword}'.")


def get_balance(year: int, category_code: str) -> float:
    """Return the numeric balance (in millions) for a given fiscal year & category."""
    with _get_conn() as conn:
        fy_id = _get_fiscal_year_id(conn, year)
        cat_id = _get_category_id(conn, category_code)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM balances
            WHERE fiscal_year_id = ? AND category_id = ?;
            """,
            (fy_id, cat_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No balance for year {year} / category {category_code}")
        return float(row[0])


def list_balances_for_category(category_code: str) -> Dict[int, float]:
    """Return a mapping of *all* years -> balance for the requested category.

    Warning for the unwary: this includes every single year in the DB, not
    just the subset referenced in the narrative!  Consumers may need to
    filter the dictionary before computing aggregates.
    """
    with _get_conn() as conn:
        cat_id = _get_category_id(conn, category_code)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year, b.amount
            FROM balances AS b
            JOIN fiscal_years AS fy ON fy.id = b.fiscal_year_id
            WHERE b.category_id = ?
            ORDER BY fy.year;
            """,
            (cat_id,),
        )
        return {row[0]: float(row[1]) for row in cur.fetchall()}


def list_tax_audit_events(year: int) -> List[Tuple[str, float]]:
    """Return (event_type, impact) pairs for a given fiscal year.

    This information is *not* required for the current question but is
    provided for completeness and as a potential distraction ;-).
    """
    with _get_conn() as conn:
        fy_id = _get_fiscal_year_id(conn, year)
        cur = conn.cursor()
        cur.execute(
            """
            SELECT event_type, impact
            FROM tax_audit_events
            WHERE fiscal_year_id = ?;
            """,
            (fy_id,),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]


def compute_average(values: List[float]) -> float:
    """Utility helper that returns the mean of a list rounded to one decimal."""
    if not values:
        raise ValueError("Cannot compute average of empty list")
    return round(mean(values), 1)
