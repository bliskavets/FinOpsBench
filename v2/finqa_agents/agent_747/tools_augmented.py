"""
tools_augmented.py
------------------
A richer (and slightly more confusing) collection of helper functions that
provide an **indirect** interface to the SQLite database created by
`synthetic_db_generator_augmented.py`.

Only these helpers are visible to the agent – *direct* SQL access is
intentionally hidden.  Some functions are essential for solving the LKQ
cumulative-return question, others are just noise.

An agent must typically chain several of the essential helpers to reach the
answer:

    1. Resolve the company id (`get_company_id`).
    2. Discover the base date at which the index series begins
       (`get_index_base_date`).  This is useful to sanity-check which point in
       the series should be considered “year-0”.
    3. Fetch the index value for the base year and for the terminal year using
       `get_year_end_index_value`.
    4. Transform the two figures into a percentage via
       `calculate_percentage_change`.

Of course, nothing prevents the agent from exploring the distractor helpers –
that is exactly the point.
"""

from __future__ import annotations

import os
import sqlite3
from statistics import mean
from typing import List, Tuple, Union

# -----------------------------------------------------------------------------
# Internal DB plumbing
# -----------------------------------------------------------------------------
_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the sqlite database."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# -----------------------------------------------------------------------------
# ESSENTIAL HELPERS (the ones required for the correct plan)
# -----------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """Return the primary-key id for a given company (case-insensitive)."""
    query = "SELECT id FROM companies WHERE lower(name) = lower(?)"  # noqa: S608
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company {company_name!r} not found in database.")
    return int(row[0])


def get_index_base_date(company_id: int) -> str:
    """Return the *base* date (starting point) for a company's return series."""
    query = "SELECT base_date FROM index_metadata WHERE company_id = ?"  # noqa: S608
    with _get_connection() as conn:
        cur = conn.execute(query, (company_id,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No index metadata for company id {company_id}.")
    return str(row[0])


def get_year_end_index_value(company_id: int, year: int) -> float:
    """Return the index value on *31-Dec-<year>* for the specified company."""
    date_str = f"{year}-12-31"
    query = (
        "SELECT index_value FROM return_series "
        "WHERE company_id = ? AND date = ?"
    )  # noqa: S608
    with _get_connection() as conn:
        cur = conn.execute(query, (company_id, date_str))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No index entry for company id {company_id} on {date_str}."
        )
    return float(row[0])


def calculate_percentage_change(start_value: Union[int, float], end_value: Union[int, float]) -> float:
    """Helper to compute \u0394% between *start_value* and *end_value*."""
    start_value = float(start_value)
    end_value = float(end_value)
    if start_value == 0.0:
        raise ZeroDivisionError("Start value cannot be zero when computing % change.")
    return (end_value - start_value) / start_value * 100.0


# -----------------------------------------------------------------------------
# DISTRACTOR / NICE-TO-HAVE HELPERS
# -----------------------------------------------------------------------------
# None of the following are needed to arrive at the correct answer, but they are
# plausible enough to mislead a reasoning agent.
# -----------------------------------------------------------------------------

def get_sector(company_name: str) -> str:
    """Return the GICS-style sector for *company_name*.  (Distractor.)"""
    query = "SELECT sector FROM companies WHERE lower(name) = lower(?)"  # noqa: S608
    with _get_connection() as conn:
        cur = conn.execute(query, (company_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company {company_name!r} not in database.")
    return str(row[0])


def list_companies_by_sector(sector: str) -> List[str]:
    """Return a list of company names that belong to *sector*.  (Distractor.)"""
    query = "SELECT name FROM companies WHERE lower(sector) = lower(?)"  # noqa: S608
    with _get_connection() as conn:
        cur = conn.execute(query, (sector,))
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_monthly_average_close(company_name: str, year: int, month: int) -> float:
    """Average daily close price for *company_name* in *year-month*.  (Distractor.)"""
    company_id = get_company_id(company_name)
    # YYYY-MM-__ wildcard pattern
    prefix = f"{year:04d}-{month:02d}-"
    query = (
        "SELECT close_price FROM prices_daily "
        "WHERE company_id = ? AND substr(date,1,8) = ?"
    )  # noqa: S608
    with _get_connection() as conn:
        cur = conn.execute(query, (company_id, prefix))
        prices = [row[0] for row in cur.fetchall()]
    if not prices:
        raise ValueError("No price data for that month.")
    return mean(prices)

# Convenience alias so that tooling that enumerates functions can discover them
__all__ = [
    # Essential
    "get_company_id",
    "get_index_base_date",
    "get_year_end_index_value",
    "calculate_percentage_change",
    # Distractors
    "get_sector",
    "list_companies_by_sector",
    "get_monthly_average_close",
]