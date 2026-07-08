import sqlite3
from functools import lru_cache
from random import choice
from typing import List, Optional

"""
tools_augmented.py
------------------
A richer toolset that operates on the augmented database produced by
`synthetic_db_generator_augmented.py`.
The tools are intentionally more granular than strictly necessary so that an
agent must chain several of them to arrive at the final answer.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached connection to the SQLite DB."""
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: tuple) -> Optional[float]:
    cur = _get_conn().cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Public ― Tool functions
# ---------------------------------------------------------------------------

def list_all_subsidiaries() -> List[str]:
    """Return a list with the registered subsidiary names (unordered)."""
    cur = _get_conn().cursor()
    cur.execute("SELECT name FROM subsidiaries")
    return [r[0] for r in cur.fetchall()]


def get_ownership_percentage(subsidiary_name: str) -> float:
    """Return the ownership percentage (economic interest) the company holds in *subsidiary_name*.

    Example
    -------
    >>> get_ownership_percentage("Light")
    21.14
    """
    value = _fetch_one(
        "SELECT ownership_pct FROM subsidiaries WHERE name = ?", (subsidiary_name,)
    )
    if value is None:
        raise ValueError(f"Subsidiary '{subsidiary_name}' not found")
    return value


def get_revenues(subsidiary_name: str, year: int) -> float:
    """Fetch revenues (in millions USD) for *subsidiary_name* in *year*."""
    value = _fetch_one(
        """
        SELECT revenues FROM income_statements
        JOIN subsidiaries USING(subsidiary_id)
        WHERE name = ? AND year = ?
        """,
        (subsidiary_name, year),
    )
    if value is None:
        raise ValueError(f"No revenue data for {subsidiary_name} in {year}")
    return value


def get_shareholders_equity(subsidiary_name: str, year: int) -> float:
    """Fetch shareholders' equity (in millions USD) for *subsidiary_name* in *year*."""
    value = _fetch_one(
        """
        SELECT shareholders_equity FROM balance_sheets
        JOIN subsidiaries USING(subsidiary_id)
        WHERE name = ? AND year = ?
        """,
        (subsidiary_name, year),
    )
    if value is None:
        raise ValueError(f"No equity data for {subsidiary_name} in {year}")
    return value

# ---------------------------------------------------------------------------
# Supplementary / distracting tools
# ---------------------------------------------------------------------------

def get_operating_income(subsidiary_name: str, year: int) -> float:
    """Return operating income (noise column)."""
    value = _fetch_one(
        """
        SELECT operating_income FROM income_statements
        JOIN subsidiaries USING(subsidiary_id)
        WHERE name = ? AND year = ?
        """,
        (subsidiary_name, year),
    )
    if value is None:
        raise ValueError(f"No operating income for {subsidiary_name} in {year}")
    return value


def get_risk_rating(subsidiary_name: str, year: int) -> str:
    """Return the (credit-like) risk rating for a subsidiary in a given year.
    Purely informational – not needed for the main task."""
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT rating FROM risk_ratings
        JOIN subsidiaries USING(subsidiary_id)
        WHERE name = ? AND year = ?
        """,
        (subsidiary_name, year),
    )
    row = cur.fetchone()
    if row is None:
        # fabricate a random rating instead of failing (adds noise)
        return choice(["AAA", "AA", "A", "BBB", "BB", "B"])
    return row[0]