"""tools.py
A minimal collection of HIGH-LEVEL helper functions ("tools") that an agent can
invoke.  They deliberately hide the underlying SQL layer so that the agent sees
only business-domain concepts.  Each tool performs **one** crisp piece of work;
chaining several of them is therefore required to reach the final answer.

The sqlite database file is expected to be located at the default name
`synthetic_finance.db` in the current working directory.  Every helper opens a
read-only connection for safety, fetches the needed information, closes the
connection and returns native Python objects that are easy for an LLM to
further process.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict

_DB_PATH = "synthetic_finance.db"

######################################################################
# Low-level internal helper (NOT exposed to the agent)               #
######################################################################

def _fetch_one(query: str, params: tuple) -> float | None:
    """Internal helper that executes a query expected to return a single cell."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

######################################################################
# --------------------------  TOOLS  ------------------------------ #
######################################################################


def get_liability_categories_for_year(year: int) -> List[str]:
    """
    Return a list with the textual names of every liability category that has a
    recorded balance for a given *year*.
    Example: ["removal costs recovered through rates", "other", ...]
    """
    rows = _fetch_all(
        """
        SELECT DISTINCT category
        FROM regulatory_liabilities
        WHERE year = ?
        ORDER BY category
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_liability_amount_by_category(year: int, category: str) -> float | None:
    """
    Retrieve the dollar amount (in millions) associated with *category* for the
    specified *year*.  Returns `None` if the pair (year, category) is not
    present in the database.
    """
    amt = _fetch_one(
        """
        SELECT amount
        FROM regulatory_liabilities
        WHERE year = ? AND LOWER(category) = LOWER(?)
        """,
        (year, category),
    )
    return amt


def compute_percentage(numerator: float, denominator: float, ndigits: int = 1) -> float | None:
    """
    Generic math helper that converts a fraction into a percent value rounded to
    *ndigits* decimal places.  Returns `None` if *denominator* is zero.
    """
    if denominator == 0:
        return None
    return round(numerator / denominator * 100, ndigits)


def get_total_regulatory_liabilities(year: int) -> float | None:
    """
    Convenience wrapper around `get_liability_amount_by_category` for the very
    common category "total regulatory liabilities".
    """
    return get_liability_amount_by_category(year, "total regulatory liabilities")
