"""tools_augmented.py
A richer abstraction layer over the *augmented* synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The database schema is star-like:
    years(id, year)
    regions(id, name)
    categories(id, name, description)
    reserves(id, year_id, category_id, region_id, amount, source_note)

Instead of exposing raw SQL the agent is expected to navigate the following
atomic tools.  Every numeric lookup now requires **multiple hops**:

1. convert user-friendly labels (e.g. 2014, "total", "extensions_and_discoveries")
   into their respective surrogate keys (IDs).
2. fetch the reserve amount using those IDs.

Extra helper and noise-producing tools are provided to enlarge the surface area
and increase the likelihood of distraction.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default path used by the augmented DB generator

# -----------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed as tools)
# -----------------------------------------------------------------------------

def _connect():
    return sqlite3.connect(DB_PATH)


def _fetch_single_value(query: str, params: tuple) -> Optional[int | float | str]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# -----------------------------------------------------------------------------
# Public tools available to the agent
# -----------------------------------------------------------------------------

def list_all_categories() -> List[str]:
    """Return the list of *category names* present in the database."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM categories ORDER BY name ASC;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def list_all_regions() -> List[str]:
    """Return the list of region names (e.g., 'u.s.', 'canada', 'total')."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM regions ORDER BY name ASC;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def list_all_years() -> List[int]:
    """Return the list of years for which at least one reserve record exists."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT year FROM years ORDER BY year ASC;")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_category_id_by_name(category_name: str) -> int:
    """Translate a *category name* into its surrogate key (ID). Raises if absent."""
    value = _fetch_single_value(
        "SELECT id FROM categories WHERE name = ?;", (category_name,)
    )
    if value is None:
        raise ValueError(f"Category '{category_name}' not found in DB")
    return int(value)


def get_region_id(region_name: str) -> int:
    """Translate a *region name* into its ID."""
    value = _fetch_single_value(
        "SELECT id FROM regions WHERE name = ?;", (region_name,)
    )
    if value is None:
        raise ValueError(f"Region '{region_name}' not found in DB")
    return int(value)


def get_year_id(year: int) -> int:
    """Translate a calendar year into its ID."""
    value = _fetch_single_value("SELECT id FROM years WHERE year = ?;", (year,))
    if value is None:
        raise ValueError(f"Year '{year}' not found in DB")
    return int(value)


def get_reserve_amount(year_id: int, category_id: int, region_id: int) -> float:
    """Return the *amount* (mmboe) stored in `reserves` for the given IDs.

    The caller is responsible for supplying valid IDs obtained via other tools.
    A ValueError is raised if the triple is absent.
    """
    value = _fetch_single_value(
        """
        SELECT amount
        FROM reserves
        WHERE year_id = ? AND category_id = ? AND region_id = ?;
        """,
        (year_id, category_id, region_id),
    )
    if value is None:
        raise ValueError(
            f"No reserve amount for year_id={year_id}, category_id={category_id}, region_id={region_id}"
        )
    return float(value)


# -----------------------------------------------------------------------------
# Additional (potentially distracting) helper tools
# -----------------------------------------------------------------------------

def get_average_revision_due_to_price(year: int, region: str = "total") -> float:
    """Return the *average* price-related revision for a given year & region.
    Not required for the main task but may look attractive.
    """
    year_id = get_year_id(year)
    region_id = get_region_id(region)
    cat_id = get_category_id_by_name("revisions_due_to_price")

    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(amount) FROM reserves
        WHERE year_id = ? AND category_id = ? AND region_id = ?;
        """,
        (year_id, cat_id, region_id),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row and row[0] is not None else 0.0


def compute_percentage(numerator: float, denominator: float) -> float:
    """Utility to convert two raw numbers into a percentage (numerator/denominator*100)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage")
    return (numerator / denominator) * 100.0
