"""tools_augmented.py
-----------------------------------------------------------------------
Augmented tool-set that sits on top of the *augmented* SQLite database
created by `synthetic_db_generator_augmented.py`.

The core path to the answer (average vested performance share units for
2011-2013) can be achieved by the following multi-hop trajectory:

1. `list_available_award_categories()`   → discover that a category named
   "performance" exists.
2. `get_years_for_award_category(name)`  → learn which fiscal years have
   vested-unit records for that category (2011, 2012, 2013 … plus some
   decoys such as 2009, 2014, 2015).
3. `get_vested_units(name, year)`        → pull the vested-unit value for
   each relevant year.
4. `compute_average(numbers)`            → calculate the arithmetic mean
   rounded to one decimal place.

Additional tools (`get_payout_units`, `compute_median`) are provided to
increase the surface area the agent must reason about but are *not*
required for the correct solution.
-----------------------------------------------------------------------
"""

from __future__ import annotations

import sqlite3
from statistics import mean, median
from typing import List

_DB_PATH = "synthetic_finance.db"  # same default used by the generator

# --------------------------------------------------------------------
# Internal helper – *not* exposed as a tool to the agent
# --------------------------------------------------------------------

def _get_connection(path: str = _DB_PATH):
    """Return a read-only SQLite connection to the synthetic DB."""
    uri = f"file:{path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# --------------------------------------------------------------------
# Public tools
# --------------------------------------------------------------------


def list_available_award_categories() -> List[str]:
    """Return the list of award-category names present in the database.

    Example
    -------
    >>> list_available_award_categories()
    ['option', 'performance', 'rsu', 'sar']
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM award_category ORDER BY name")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_years_for_award_category(category_name: str) -> List[int]:
    """Given an award-category name, list the fiscal years for which *vested*
    unit information exists.

    The years are returned in ascending order.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT fy.year
            FROM vested_unit vu
            JOIN award_category ac ON ac.id = vu.award_category_id
            JOIN fiscal_year fy   ON fy.id = vu.fiscal_year_id
            WHERE ac.name = ?
            ORDER BY fy.year
            """,
            (category_name,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_vested_units(category_name: str, year: int) -> int:
    """Return the vested-unit figure for a given *category* and *year*.

    Raises
    ------
    KeyError
        If no matching record is found.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT vu.units
            FROM vested_unit vu
            JOIN award_category ac ON ac.id = vu.award_category_id
            JOIN fiscal_year fy   ON fy.id = vu.fiscal_year_id
            WHERE ac.name = ? AND fy.year = ?
            """,
            (category_name, year),
        )
        row = cur.fetchone()
    if row is None:
        raise KeyError(f"No vested-unit data for category '{category_name}' in {year}.")
    return row[0]


# ----------------------- optional / distraction ----------------------

def get_payout_units(category_name: str, year: int) -> int | None:
    """Return payout-unit amount for a category/year if it exists, else None.

    This table is *not* needed to answer the main question but may be
    useful for other analyses.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pu.units
            FROM payout_unit pu
            JOIN award_category ac ON ac.id = pu.award_category_id
            JOIN fiscal_year fy   ON fy.id = pu.fiscal_year_id
            WHERE ac.name = ? AND fy.year = ?
            """,
            (category_name, year),
        )
        row = cur.fetchone()
    return row[0] if row else None


def compute_average(values: List[int | float]) -> float:
    """Compute the arithmetic mean rounded to one decimal place."""
    if not values:
        raise ValueError("'values' list must not be empty.")
    return round(mean(values), 1)


def compute_median(values: List[int | float]) -> float:
    """Return the median of a list (two-decimal precision)."""
    if not values:
        raise ValueError("'values' list must not be empty.")
    return round(median(values), 2)
