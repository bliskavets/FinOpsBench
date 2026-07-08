"""Augmented set of *narrow* tools for the rental-expense scenario.

The database layout is now richer (company table, category dimension, etc.)
so the tools purposely expose *small* operations that an agent must compose.
Nothing here gives direct SQL access.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

###############################################################################
# Internal helpers – NOT exposed to the agent
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetchall(sql: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(sql: str, params: Tuple = ()) -> Tuple:
    rows = _fetchall(sql, params)
    if not rows:
        raise ValueError("Query returned no rows: %s – %s" % (sql, params))
    return rows[0]

###############################################################################
# Public tools (agent-visible)
###############################################################################

def list_companies() -> List[str]:
    """Return the list of company names present in the database (alphabetical)."""
    rows = _fetchall("SELECT name FROM companies ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_rental_categories() -> List[str]:
    """Return the list of rental-expense categories (e.g. warehouse, equipment)."""
    rows = _fetchall("SELECT name FROM rental_categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_rental_expense(company_name: str, year: int, category: str) -> float:
    """Fetch the rental expense (millions USD) for *company* × *year* × *category*.

    Parameters
    ----------
    company_name : str
        Exact company name (case-insensitive match performed under the hood).
    year : int
        Fiscal year (e.g. 2007).
    category : str
        Rental category (e.g. "warehouse"). Case-insensitive.
    """
    sql = (
        """
        SELECT re.amount_millions
        FROM   rental_expenses  re
        JOIN   companies        c  ON c.company_id = re.company_id
        JOIN   rental_categories rc ON rc.category_id = re.category_id
        WHERE  lower(c.name)  = lower(?)
          AND  re.year        = ?
          AND  lower(rc.name) = lower(?);
        """
    )
    amt, = _fetchone(sql, (company_name, year, category))
    # All data stored with one-decimal precision already.
    return round(float(amt), 1)


def get_rental_expense_breakdown(company_name: str, year: int) -> Dict[str, float]:
    """Return a mapping {category -> amount} for the given company / year."""
    sql = (
        """
        SELECT rc.name, re.amount_millions
        FROM   rental_expenses re
        JOIN   companies        c  ON c.company_id = re.company_id
        JOIN   rental_categories rc ON rc.category_id = re.category_id
        WHERE  lower(c.name) = lower(?) AND re.year = ?;
        """
    )
    rows = _fetchall(sql, (company_name, year))
    if not rows:
        raise ValueError(f"No rental-expense rows for company={company_name!r}, year={year}.")
    return {cat: round(float(val), 1) for cat, val in rows}


def compute_sum(numbers: List[float]) -> float:
    """Return the *sum* of *numbers* (rounded to one decimal)."""
    return round(sum(numbers), 1)


def compute_percentage_change(old_value: float, new_value: float, *, as_string: bool = False):
    """Compute percentage change from *old_value* → *new_value*.

    If *as_string* is True → nearest integer + "%" suffix.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from 0.")
    pct = (new_value - old_value) / old_value * 100.0
    return f"{round(pct)}%" if as_string else pct
