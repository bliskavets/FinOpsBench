import os
import sqlite3
from typing import List, Dict, Tuple

"""
A richer toolset that operates on the *augmented* synthetic finance database created
by `synthetic_db_generator_augmented.py`.
The goal is to expose functionality that – when combined – allows an agent to solve
our target question (percentage of stock-based compensation represented by stock
options in 2018) through multiple reasoning hops while simultaneously offering
plausible but ultimately irrelevant detours.
"""

###############################################################################
# Locate database                                                             #
###############################################################################

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Open the SQLite database in read-only mode and return the connection."""
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Core tools (useful for the correct solution)                                #
###############################################################################

def list_categories_by_classification(classification: str) -> List[str]:
    """
    Return *all* compensation category names that belong to the provided
    `classification` (e.g. "stock_based", "cash", "benefits").

    Example
    -------
    list_categories_by_classification("stock_based")  →
        ["espp", "rsus", "stock_options"]  (order is alphabetical)
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT name
              FROM compensation_categories
             WHERE classification = ?
             ORDER BY name
            """,
            (classification,),
        )
        return [row[0] for row in cur.fetchall()]


def get_yearly_compensation(year: int, category: str) -> float:
    """
    Return the aggregated *amount* of the specified `category` recorded for the
    given `year`.

    Raises
    ------
    ValueError
        If no matching (year, category) record exists.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT yc.amount
              FROM yearly_compensation AS yc
              JOIN compensation_categories AS cc USING(category_id)
             WHERE yc.year = ?
               AND cc.name = ?
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data found for year={year}, category='{category}'")
        return float(row[0])


def list_available_years() -> List[int]:
    """Return a sorted list of years for which the database contains data."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT year FROM years ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]


def get_category_classification(category: str) -> str:
    """
    Return the *classification* (e.g. "stock_based", "cash", …) of the supplied
    compensation `category`.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            "SELECT classification FROM compensation_categories WHERE name = ?",
            (category,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown category '{category}'")
        return str(row[0])

###############################################################################
# Supplementary / distracting tools                                           #
###############################################################################

def get_employee_compensation(emp_id: int, year: int, category: str) -> float:
    """
    Return the *amount* of the specified `category` granted to a single employee
    (`emp_id`) in a specific `year`.

    This granular information is *not* required for answering the main question
    but is exposed here to enlarge the search space.
    """
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(
            """
            SELECT ec.amount
              FROM employee_compensation AS ec
              JOIN compensation_categories AS cc USING(category_id)
             WHERE ec.emp_id = ?
               AND ec.year = ?
               AND cc.name = ?
            """,
            (emp_id, year, category),
        )
        row = cur.fetchone()
        if row is None:
            # Absence of per-employee data is not exceptional – return 0 to avoid noise.
            return 0.0
        return float(row[0])


def list_all_categories() -> List[str]:
    """Return *all* compensation category names regardless of classification."""
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM compensation_categories ORDER BY name")
        return [r[0] for r in cur.fetchall()]