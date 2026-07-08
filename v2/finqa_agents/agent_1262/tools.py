import os
import sqlite3
from typing import List, Tuple, Optional

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper / internal utility (NOT exposed as a tool to the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: Tuple) -> Optional[float]:
    """Execute a query expected to return a single numeric value."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. "
            "Make sure synthetic_db_generator.py has been executed first."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        if row is None:
            return None
        return row[0]

# ---------------------------------------------------------------------------
# TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

def get_regulatory_liability_amount(year: int, category: str) -> float:
    """
    Retrieve the dollar amount recorded for a specific regulatory liability
    category in a given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest. Example: 2017.
    category : str
        The exact category name to look up (case-insensitive match).
        Example: "income taxes recovered through rates".

    Returns
    -------
    float
        The amount in millions of U.S. dollars. Returns ``None`` if the
        category is not found for that year.
    """
    query = (
        """
        SELECT amount
        FROM regulatory_liabilities
        WHERE year = ? AND LOWER(category) = LOWER(?)
        """
    )
    return _fetch_single_value(query, (year, category))


def get_total_regulatory_liabilities(year: int) -> float:
    """
    Retrieve the total regulatory liabilities amount for a given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest. Example: 2017.

    Returns
    -------
    float
        The total regulatory liabilities for the specified year (in millions
        of U.S. dollars), or ``None`` if the data is not available.
    """
    query = (
        """
        SELECT amount
        FROM regulatory_liabilities
        WHERE year = ? AND LOWER(category) = 'total regulatory liabilities'
        """
    )
    return _fetch_single_value(query, (year,))
