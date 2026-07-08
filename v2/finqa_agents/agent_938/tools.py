import sqlite3
from functools import lru_cache
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location set by the db generator


@lru_cache(maxsize=1)
def _get_conn() -> sqlite3.Connection:
    """Return a cached sqlite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


# ---------------------------- BASIC UTILITIES ---------------------------- #


def list_cost_categories() -> List[str]:
    """Return the list of all cost category names present in the dataset."""
    cur = _get_conn().cursor()
    cur.execute("SELECT category_name FROM cost_categories ORDER BY category_name")
    return [row[0] for row in cur.fetchall()]


def get_category_id(category_name: str) -> Optional[int]:
    """Given a category name, return its internal identifier (or None if not found)."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT id FROM cost_categories WHERE category_name = ?", (category_name,)
    )
    row = cur.fetchone()
    return None if row is None else row[0]


def get_cost_by_category_id(category_id: int, year: int) -> Optional[int]:
    """Return the dollar amount for the given (category_id, year) combination.

    Parameters
    ----------
    category_id : int
        Internal primary key of the desired cost category.
    year : int
        Fiscal year of interest (e.g., 2017, 2018).

    Returns
    -------
    int or None
        The amount in whole USD dollars, or None if the record does not exist.
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT amount
        FROM capitalized_costs
        WHERE category_id = ? AND year = ?
        """,
        (category_id, year),
    )
    row = cur.fetchone()
    return None if row is None else row[0]


def list_years_for_category(category_id: int) -> List[int]:
    """Return all fiscal years available for a given category id, sorted ascending."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT DISTINCT year FROM capitalized_costs WHERE category_id = ? ORDER BY year",
        (category_id,),
    )
    return [row[0] for row in cur.fetchall()]