import sqlite3
from pathlib import Path
from typing import List, Union

# Default path where the synthetic database is created by ``synthetic_db_generator.py``
_DB_PATH = Path("synthetic_finance.db")

###############################################################################
#                             Low-level helpers                              #
###############################################################################

def _query_single_value(query: str, params: tuple = ()) -> Union[int, float, None]:
    """Execute a query that should return a single scalar value (one row, one column)."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {_DB_PATH.absolute()}. "
            "Run 'synthetic_db_generator.py' first."
        )
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


###############################################################################
#                               Public tools                                 #
###############################################################################

def list_available_fiscal_years() -> List[int]:
    """
    Return a sorted list of fiscal years for which the database contains MFC
    financial data.
    """
    if not _DB_PATH.exists():
        return []
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT fiscal_year FROM mfc_financials ORDER BY fiscal_year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_operating_margin(year: int) -> float:
    """
    Retrieve the operating margin percent for MFC for *year*.

    Example: ``get_operating_margin(2013)`` → ``18.4``
    """
    margin = _query_single_value(
        "SELECT operating_margin FROM mfc_financials WHERE fiscal_year = ?", (year,)
    )
    if margin is None:
        raise ValueError(f"No operating margin found for fiscal year {year}.")
    return float(margin)


def compute_average(numbers: List[float]) -> float:
    """
    Compute the arithmetic mean of a non-empty list of numbers.

    The agent can use this helper after collecting the values via other tools.
    """
    if not numbers:
        raise ValueError("Input list is empty; cannot compute average.")
    return sum(numbers) / len(numbers)
