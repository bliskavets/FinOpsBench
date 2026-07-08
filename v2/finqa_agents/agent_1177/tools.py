import sqlite3
import os
from typing import Optional

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None):
    """Return a connection to the local SQLite DB that stores the synthetic finance data."""
    path = db_path or _DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Database file '{path}' not found. Make sure the DB is generated before using the tools."
        )
    return sqlite3.connect(path)


# ---------------------------  TOOL DEFINITIONS  --------------------------- #

def get_other_earnings_amount(year: int, category: str) -> float:
    """
    Retrieve the numeric amount (in millions) for a particular *category* of the
    "Other earnings" disclosure for a specified *year*.

    Parameters
    ----------
    year : int
        Four-digit calendar year (e.g., 2010).
    category : str
        Name of the category, e.g. "interest income", "royalty income", etc.
        Case-insensitive.

    Returns
    -------
    float
        The amount associated with that category and year (positive number for
        income, negative for loss where applicable).
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """SELECT amount FROM other_earnings
                   WHERE year = ? AND LOWER(category) = LOWER(?)""",
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No data found for category '{category}' in year {year} inside Other Earnings table."
            )
        return float(row[0])


def get_stock_based_comp_cost(year: int) -> float:
    """
    Return the total stock-based compensation cost (in millions) that was
    recognized in the income statement for a given calendar *year*.

    Parameters
    ----------
    year : int
        Four-digit calendar year (e.g., 2010).

    Returns
    -------
    float
        The cost amount (always positive, representing an expense).
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT cost FROM stock_based_comp WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No stock-based compensation cost entry stored for year {year}."
            )
        return float(row[0])


# A small helper tool that could assist an agent but is *not* strictly necessary
# for solving the task.  It is provided to encourage multi-step reasoning.

def compare_amounts_is_first_greater(first_amount: float, second_amount: float) -> bool:
    """
    Compare two numeric amounts and return *True* iff *first_amount* is strictly
    greater than *second_amount*.

    This helper makes it possible for an agent to delegate the raw comparison
    instead of performing it in-prompt.
    """
    return first_amount > second_amount
