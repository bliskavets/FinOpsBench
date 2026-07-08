import sqlite3
from pathlib import Path
from typing import List

# Default database location (will be created by synthetic_db_generator.py)
DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Tools the agent can use
###############################################################################

def get_available_equity_years() -> List[int]:
    """
    Return a sorted list with all years for which equity-securities values
    are stored in the database.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM equity_securities ORDER BY year ASC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_equity_value_millions(year: int) -> float:
    """
    Given a year, return the equity-securities net-revenue figure (in millions)
    for that year. Raises ValueError if the year is not present.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT value_millions FROM equity_securities WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No equity-securities data for year {year}.")
    return float(row[0])


def calculate_mean(values: List[float]) -> float:
    """
    Compute the arithmetic mean of a list of numeric values. Returned as a float.
    """
    if not values:
        raise ValueError("Cannot compute mean of empty list.")
    return sum(values) / len(values)
