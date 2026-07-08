"""tools_augmented.py
A richer set of helper tools that sit on top of the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The tools are deliberately granular so that an agent must perform several
reasoning hops (e.g. company ➜ divisions ➜ division-level staff ➜ aggregation
➜ percentage change) to arrive at the final answer.

Only read-only access to the SQLite database is exposed.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Internal helpers
# -----------------------------------------------------------------------------
_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the augmented synthetic DB."""
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Exposed TOOLS – these will be made available to the agent.
# -----------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list with the *names* of all companies stored in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM companies ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str) -> int:
    """Resolve a company name to its internal numeric ID.

    Raises
    ------
    ValueError
        If the provided company name does not exist in the DB.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT company_id FROM companies WHERE name = ?", (company_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' not found in database.")
        return row[0]


def list_divisions_for_company(company_id: int) -> List[Tuple[int, str]]:
    """Return a list of (division_id, division_name) tuples for a given company."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT division_id, name
            FROM divisions
            WHERE company_id = ?
            ORDER BY division_id
            """,
            (company_id,),
        )
        return cur.fetchall()


def get_division_staff_count(division_id: int, year: int) -> int:
    """Return the staff count for a specific division and fiscal year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT staff_count
            FROM division_staff_counts
            WHERE division_id = ? AND year = ?
            """,
            (division_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No staff data for division_id={division_id} in year {year}."
            )
        return row[0]


def compute_sum(numbers: List[int]) -> int:
    """Return the arithmetic sum of the provided list of integers."""
    return sum(numbers)


def compute_percentage_change(new_value: int, old_value: int, decimals: int = 1) -> str:
    """Compute percentage change, nicely formatted with a trailing '%'."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    change = (new_value - old_value) / old_value * 100
    rounded = round(change, decimals)
    return f"{int(rounded) if rounded == int(rounded) else rounded}%"


# -----------------------------------------------------------------------------
# Distractor / Decoy tools (not needed for the correct plan)
# -----------------------------------------------------------------------------

def get_misc_expenses(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Return miscellaneous expense categories and their amounts for a company/year.

    This tool is **irrelevant** for answering the staff-percentage question but
    could mislead a careless agent.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT category, amount_mn
            FROM miscellaneous_expenses
            WHERE company_id = ? AND year = ?
            ORDER BY category
            """,
            (company_id, year),
        )
        return cur.fetchall()


__all__ = [
    "list_companies",
    "get_company_id",
    "list_divisions_for_company",
    "get_division_staff_count",
    "compute_sum",
    "compute_percentage_change",
    # Decoy
    "get_misc_expenses",
]
