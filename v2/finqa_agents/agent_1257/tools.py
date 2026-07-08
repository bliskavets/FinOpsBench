import sqlite3
from pathlib import Path
from typing import List, Union

# Path to the sqlite DB that synthetic_db_generator.py creates
_DB_PATH = Path("synthetic_finance.db")

######################################################################
# Internal helpers (NOT exposed as tools)
######################################################################

def _get_connection():
    """Return a read-only connection to the finance DB (creates file if missing)."""
    # The database is always created by synthetic_db_generator before any tool is called.
    return sqlite3.connect(_DB_PATH)

######################################################################
# Public tools for the agent
######################################################################

def list_available_years() -> List[int]:
    """
    Return a sorted list of all years for which Space Systems financial data exists.
    This can be used to discover what years are stored in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM space_systems_financials ORDER BY year;")
        years = [row[0] for row in cur.fetchall()]
    return years


def get_operating_profit(year: int) -> int:
    """
    Retrieve the operating profit (in millions) for the Space Systems segment for the
    specified year.

    Args:
        year: calendar year (e.g., 2013)

    Returns:
        Operating profit for that year, expressed in millions of dollars.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT operating_profit_mil FROM space_systems_financials WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No operating profit data for year {year}")
        return int(row[0])


def compute_average(numbers: List[Union[int, float]]) -> float:
    """
    Compute the arithmetic mean of a non-empty list of numbers.

    The result is returned as a float even if the inputs are integers. Rounding, if
    needed, is left to the caller so that the caller can choose the desired level
    of precision (e.g., rounding to the nearest whole number).
    """
    if not numbers:
        raise ValueError("List of numbers is empty; cannot compute average.")
    return sum(numbers) / len(numbers)
