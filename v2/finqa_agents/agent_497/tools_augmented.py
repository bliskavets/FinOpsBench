"""tools_augmented.py

A richer set of helper functions ("tools") that expose a *subset* of the
information contained in the augmented synthetic database created by
`synthetic_db_generator_augmented.py`.  Each function is designed to be small
and composable so that an agent has to perform several hops to obtain the final
answer.

All public functions are intended to be called by an LLM-based agent that has
access only to natural-language descriptions of the tools.
"""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default path used by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers – *not* meant to be called directly by agents
# ---------------------------------------------------------------------------

def _open_conn() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the finance DB."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _magnitude_to_millions(amount: float, magnitude: str) -> float:
    """Convert a numeric amount + its magnitude string to millions of USD."""
    magnitude = magnitude.lower().strip()
    if magnitude.startswith("billion"):
        return amount * 1_000.0  # 1 billion = 1,000 million
    elif magnitude.startswith("million"):
        return amount
    else:
        raise ValueError(f"Unknown magnitude '{magnitude}' – expected 'million' or 'billion'.")


# ---------------------------------------------------------------------------
# Tools available to the agent
# ---------------------------------------------------------------------------

def list_asset_categories(finite_life_only: bool = True) -> List[Tuple[int, str]]:
    """
    Retrieve a list of intangible-asset categories.

    Parameters
    ----------
    finite_life_only : bool, default True
        When True, only categories marked as *finite-lived* are returned.

    Returns
    -------
    list of (category_id, name)
    """
    query = "SELECT category_id, name FROM asset_category"
    params = []
    if finite_life_only:
        query += " WHERE finite_life = 1"
    query += " ORDER BY category_id"

    with _open_conn() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return [(int(cid), name) for cid, name in rows]


def get_amortisation_years(category_id: int) -> List[int]:
    """Return the list of fiscal years for which an amortisation figure exists."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT fiscal_year
            FROM amortisation_schedule
            WHERE category_id = ?
            ORDER BY fiscal_year
            """,
            (category_id,),
        )
        rows = cur.fetchall()
    return [int(y) for (y,) in rows]


def get_amortisation_expense(category_id: int, year: int) -> float:
    """
    Return the amortisation expense (in *millions* of USD) for a given
    category and fiscal year.  Raises ValueError if no row is found.
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT expense_mn
            FROM amortisation_schedule
            WHERE category_id = ? AND fiscal_year = ?
            """,
            (category_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No amortisation data for category_id={category_id}, year={year}")
    return float(row[0])


def search_credit_facilities(keyword: str) -> List[Tuple[int, str]]:
    """
    Search for credit facilities whose *name* contains the provided keyword
    (case-insensitive).  Returns a list of (facility_id, name) tuples ordered
    by `facility_id`.
    """
    pattern = f"%{keyword.lower()}%"
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT facility_id, name
            FROM facility
            WHERE LOWER(name) LIKE ?
            ORDER BY facility_id
            """,
            (pattern,),
        )
        rows = cur.fetchall()
    return [(int(fid), name) for fid, name in rows]


def get_facility_limits(facility_id: int) -> List[Tuple[str, float, str]]:
    """
    Return *all* limit records for a given facility.

    The result is a list of tuples: (as_of_date ISO-string, limit_amount, magnitude)
    where:
        as_of_date  – e.g. '2009-12-31'
        limit_amount – numeric component (e.g. 2.5)
        magnitude    – 'million' or 'billion'

    The caller is expected to pick the appropriate record and, if needed,
    convert it to millions using the helper `convert_to_millions`.
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT as_of_date, limit_amount, magnitude
            FROM facility_limit
            WHERE facility_id = ?
            ORDER BY as_of_date
            """,
            (facility_id,),
        )
        rows = cur.fetchall()
    return [(str(d), float(a), str(mag)) for d, a, mag in rows]


def convert_to_millions(amount: float, magnitude: str) -> float:
    """Public wrapper that converts an amount marked as million/billion to millions."""
    return _magnitude_to_millions(amount, magnitude)


def get_latest_limit_before(facility_id: int, as_of: str) -> float:
    """
    Convenience tool: obtain *one* limit figure (in millions) for a facility as
    of a specific cut-off date.  The function selects the most recent
    `facility_limit` record with `as_of_date` <= the provided ISO date string.

    Example
    -------
    >>> get_latest_limit_before(1, "2010-01-01")
    2500.0
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT limit_amount, magnitude
            FROM facility_limit
            WHERE facility_id = ? AND as_of_date <= ?
            ORDER BY as_of_date DESC
            LIMIT 1
            """,
            (facility_id, as_of),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No limit found for facility_id={facility_id} prior to {as_of}."
        )
    amount, magnitude = row
    return _magnitude_to_millions(amount, magnitude)
