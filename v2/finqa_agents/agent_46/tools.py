import sqlite3
from pathlib import Path
from typing import List

# Path to the SQLite database produced by ``synthetic_db_generator.py``
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

######################################################################
#                              TOOLS                                #
######################################################################

def get_available_years_for_first_quarter() -> List[int]:
    """
    Return a list of all years for which first-quarter long-term incentive
    plan grants exist in the database.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year
        FROM long_term_incentive_grants
        WHERE quarter = 1
        ORDER BY year DESC;
        """
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_units_granted(year: int, quarter: int = 1) -> int:
    """
    Given a *year* (and optionally a *quarter* – default is 1), return the
    number of performance-based restricted stock units granted under the
    company’s long-term incentive plan for that period.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT units_granted
        FROM long_term_incentive_grants
        WHERE year = ? AND quarter = ?;
        """,
        (year, quarter),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No grant record found for year {year}, quarter {quarter}.")
    return row[0]


def calculate_average_units(units: List[int]) -> int:
    """
    Compute the integer average (rounded to the nearest whole unit) of the
    provided list of *units* granted.  The function simply performs an
    arithmetic mean over the list and rounds to the nearest integer using
    standard Python rounding rules (ties to even).
    """
    if not units:
        raise ValueError("The *units* list must contain at least one element.")
    return int(round(sum(units) / len(units)))

__all__ = [
    "get_available_years_for_first_quarter",
    "get_units_granted",
    "calculate_average_units",
]