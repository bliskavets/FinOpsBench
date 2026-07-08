import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Low-level helpers (not exposed as tools)                                    #
###############################################################################

def _fetch_single(query: str, params: tuple):
    """Utility that runs a query expected to return a single value."""
    with sqlite3.connect(str(_DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the specified parameters.")
        return row[0]

###############################################################################
# Public tools                                                                #
###############################################################################

def get_available_years() -> List[int]:
    """Return a sorted list of years for which index values exist in the DB."""
    query = "SELECT DISTINCT year FROM index_values ORDER BY year"
    with sqlite3.connect(str(_DB_PATH)) as conn:
        years = [r[0] for r in conn.execute(query)]
    return years


def get_index_value_for_year(index_name: str, year: int) -> float:
    """Return the cumulative return value for the given index and year.
    Example: get_index_value_for_year("s&p financial index", 2015) -> 164.15
    """
    query = "SELECT value FROM index_values WHERE index_name = ? AND year = ?"
    return float(_fetch_single(query, (index_name.lower(), year)))


def calculate_percentage_return(initial_value: float, final_value: float) -> str:
    """Calculate percentage change from initial_value to final_value.
    The result is formatted with two decimals and suffixed with a % sign.
    Example: calculate_percentage_return(100.0, 164.15) -> "64.15%"
    """
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when computing return.")
    pct = (final_value - initial_value) / initial_value * 100
    return f"{pct:.2f}%"