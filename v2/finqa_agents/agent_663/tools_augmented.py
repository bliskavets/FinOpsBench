import sqlite3
from typing import List

"""
Augmented Tools for Stock Compensation Environment
=================================================
These are higher-level, human-friendly helper functions ("tools") that wrap the
underlying SQLite database produced by *synthetic_db_generator_augmented.py*.
All SQL access is hidden behind these abstractions so that an agent needs to
compose multiple tool calls to obtain the final answer.
"""

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default database path

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Execute *query* with *params* and return the first column of the first row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError(f"No result for query: {query} params: {params}")
    return row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Exposed tools (importable and callable by an agent)
# ---------------------------------------------------------------------------

def get_category_id(category_name: str) -> int:
    """
    Return the internal numeric identifier for a given compensation *category*.
    While usually not directly useful for end-users, it can be combined with
    other tools that expect IDs.
    """
    return int(
        _fetch_one(
            "SELECT id FROM categories WHERE LOWER(name)=LOWER(?)", (category_name,)
        )
    )


def list_available_regions() -> List[str]:
    """Return a list of all geographic regions present in the database."""
    rows = _fetch_all("SELECT name FROM regions ORDER BY name;")
    return [r[0] for r in rows]


def list_years_for_category(category_name: str) -> List[int]:
    """
    List all fiscal years for which *category_name* data exist (across any
    region).  Useful for discovery when the exact years are not known.
    """
    query = (
        """
        SELECT DISTINCT fy.year
        FROM compensation_entries ce
        JOIN categories c  ON ce.category_id = c.id
        JOIN fiscal_years fy ON ce.year_id = fy.id
        WHERE LOWER(c.name)=LOWER(?)
        ORDER BY fy.year
        """
    )
    rows = _fetch_all(query, (category_name,))
    return [r[0] for r in rows]


def get_amount_by_category_year_region(category_name: str, year: int, region_name: str) -> int:
    """
    Return the stock-compensation amount (in millions) for a *category* / *year*
    **in a specific region**.  This is a granular view that can be aggregated
    with other calls.
    """
    query = (
        """
        SELECT ce.amount_million
        FROM compensation_entries ce
        JOIN categories c   ON ce.category_id = c.id
        JOIN fiscal_years fy ON ce.year_id  = fy.id
        JOIN regions r      ON ce.region_id = r.id
        WHERE LOWER(c.name)=LOWER(?) AND fy.year=? AND LOWER(r.name)=LOWER(?)
        """
    )
    return int(_fetch_one(query, (category_name, year, region_name)))


def get_total_compensation_for_category_year(category_name: str, year: int) -> int:
    """
    Return the **total** compensation (in millions) for *category_name* and
    *year*, summed across all regions.
    """
    query = (
        """
        SELECT SUM(ce.amount_million)
        FROM compensation_entries ce
        JOIN categories c   ON ce.category_id = c.id
        JOIN fiscal_years fy ON ce.year_id  = fy.id
        WHERE LOWER(c.name)=LOWER(?) AND fy.year=?
        """
    )
    return int(_fetch_one(query, (category_name, year)))


def get_total_compensation_for_year(year: int) -> int:
    """
    Return the company-wide total stock-based compensation (all categories,
    all regions) for the given *year*.  Mostly a distractor for the target
    question but potentially useful for other tasks.
    """
    query = (
        """
        SELECT SUM(ce.amount_million)
        FROM compensation_entries ce
        JOIN fiscal_years fy ON ce.year_id = fy.id
        WHERE fy.year=?
        """
    )
    return int(_fetch_one(query, (year,)))


# ---------------------------------------------------------------------------
# __all__ for clean import *
# ---------------------------------------------------------------------------

__all__ = [
    "get_category_id",
    "list_available_regions",
    "list_years_for_category",
    "get_amount_by_category_year_region",
    "get_total_compensation_for_category_year",
    "get_total_compensation_for_year",
]