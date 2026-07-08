"""tools.py

A curated set of abstractions that allow an agent to retrieve information
from the synthetic_finance.db SQLite database without exposing raw SQL
capabilities.  These tools are sufficient (but not excessive) for solving
questions related to the debit-valuation-adjustment (DVA) sensitivity table
that was generated in **synthetic_db_generator.py**.
"""

import os
import sqlite3
from typing import List, Union

_DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: tuple) -> List[tuple]:
    """Execute a read-only SQL query against the SQLite DB and return rows."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH}' – did you run the generator?"
        )
    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_available_years() -> List[int]:
    """Return a list of financial years for which DVA sensitivity data exists.

    Example:
        >>> get_available_years()
        [2009, 2010]
    """
    rows = _run_query(
        "SELECT year FROM credit_spread_sensitivity ORDER BY year ASC;", tuple()
    )
    return [int(r["year"]) for r in rows]


def get_basis_point_increase(year: Union[int, str]) -> float:
    """Return the one-basis-point increase (in millions of USD) for *year*.

    Args:
        year: The calendar year as int or str (e.g., 2010).

    Returns:
        Floating-point value representing the sensitivity (millions USD).

    Raises:
        ValueError: If the requested year is not found in the database.
    """
    try:
        year_int = int(year)
    except Exception as exc:  # noqa: BLE001
        raise ValueError("Year must be castable to int") from exc

    rows = _run_query(
        "SELECT basis_point_increase FROM credit_spread_sensitivity WHERE year = ?;",
        (year_int,),
    )
    if not rows:
        raise ValueError(f"No DVA sensitivity data found for year {year_int}.")
    return float(rows[0]["basis_point_increase"])


# A registry that external orchestration frameworks (e.g., smol-agents) can use
# to discover the available tools without importing everything by hand.
__all__ = [
    "get_available_years",
    "get_basis_point_increase",
]