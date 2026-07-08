import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict

"""
Augmented toolset that provides controlled access to the synthetic_finance.db
created by synthetic_db_generator_augmented.py.

The main path to the answer requires the agent to:
1. Discover the liability categories.
2. Identify the "Deferred Compensation and Benefit Liability" category.
3. List the available years for that liability category.
4. Retrieve the liability amounts for 2017 and 2018.
5. Compute the percentage decrease between the two amounts.

Several extra (distractor) tools are also exposed to enlarge the search space.
All SQL is executed through read-only connections so that agents cannot corrupt
or reveal the full database in one step.
"""

DB_PATH = Path("synthetic_finance.db")

#######################################################################
# Internal helpers (NOT exported)                                     #
#######################################################################

def _connect_ro() -> sqlite3.Connection:
    """Return a new read-only SQLite connection to the database."""
    uri = DB_PATH.resolve().as_uri().replace("file://", "file:////") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _get_category_id(category_name: str) -> int:
    """Resolve a human-readable category name to its internal id."""
    with _connect_ro() as conn:
        cur = conn.execute(
            """
            SELECT category_id FROM liability_category
            WHERE name = ?
            """,
            (category_name,),
        )
        row = cur.fetchone()
    if row is None:
        raise KeyError(f"Unknown liability/expense category: '{category_name}'.")
    return row[0]

#######################################################################
# Public tools                                                        #
#######################################################################

def list_liability_categories() -> List[str]:
    """Return the names of all liability categories stored in the database."""
    with _connect_ro() as conn:
        cur = conn.execute(
            """
            SELECT name FROM liability_category
            ORDER BY name
            """
        )
        names = [row[0] for row in cur.fetchall()]
    return names


def list_expense_categories() -> List[str]:
    """Return the names of all categories that contain expense data.

    For most categories this list will match the liability categories, but
    agents cannot assume a one-to-one correspondence.  This tool exists mainly
    as a distractor.
    """
    # The expense table references the same category table, therefore the logic
    # is the same — but the agent does not necessarily know that.
    return list_liability_categories()


def list_liability_years(category_name: str) -> List[int]:
    """Given a liability category name, return a sorted list of years for which
    liability amounts are available."""
    cat_id = _get_category_id(category_name)
    with _connect_ro() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT year FROM liability_amount
            WHERE category_id = ?
            ORDER BY year
            """,
            (cat_id,),
        )
        years = [row[0] for row in cur.fetchall()]
    return years


def get_liability_amount(category_name: str, year: int) -> float:
    """Return the liability *amount* (in millions) for the given category/year."""
    cat_id = _get_category_id(category_name)
    with _connect_ro() as conn:
        cur = conn.execute(
            """
            SELECT amount FROM liability_amount
            WHERE category_id = ? AND year = ?
            """,
            (cat_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise KeyError(f"No liability data for category '{category_name}' in year {year}.")
    return float(row[0])


def get_expense_amount(category_name: str, year: int) -> float:
    """Return *expense* amount for the given category/year (distractor)."""
    cat_id = _get_category_id(category_name)
    with _connect_ro() as conn:
        cur = conn.execute(
            """
            SELECT amount FROM expense_amount
            WHERE category_id = ? AND year = ?
            """,
            (cat_id, year),
        )
        row = cur.fetchone()
    if row is None:
        raise KeyError(f"No expense data for category '{category_name}' in year {year}.")
    return float(row[0])


def compute_percentage_decrease(previous_value: float, current_value: float, decimals: int = 2) -> str:
    """Return the percentage *decrease* from `previous_value` to `current_value`.

    Parameters
    ----------
    previous_value : float
        Baseline value (e.g. 2017 amount).
    current_value : float
        Newer value to compare against the baseline (e.g. 2018 amount).
    decimals : int, default 2
        Number of decimal digits to include in the formatted result.
    """
    if previous_value == 0:
        raise ZeroDivisionError("previous_value cannot be zero when computing percentage decrease.")
    percent = (previous_value - current_value) / previous_value * 100
    return f"{percent:.{decimals}f}%"


__all__ = [
    # Discovery helpers
    "list_liability_categories",
    "list_expense_categories",  # distractor
    # Liability tools (main path)
    "list_liability_years",
    "get_liability_amount",
    # Expense tools (distractor)
    "get_expense_amount",
    # Numeric helper
    "compute_percentage_decrease",
]