import os
import sqlite3
from typing import List

# Path to the SQLite DB created by ``synthetic_db_generator.py``
DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")

###########################
# TOOL IMPLEMENTATIONS    #
###########################

def list_tracked_years() -> List[int]:
    """
    Return a list with every fiscal year for which an effective tax rate
    is stored in the internal finance database.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM tax_rates ORDER BY year DESC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_tax_rate_for_year(year: int) -> float:
    """
    Given a fiscal year (e.g. 2010), return the corresponding effective tax
    rate as a percentage number (e.g. 24.0 for 24%).

    If the year is not present in the database, a ValueError is raised.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT effective_rate FROM tax_rates WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No tax rate recorded for year {year}.")
    return float(row[0])


def calculate_average_rate(rates: List[float]) -> float:
    """
    Compute the arithmetic mean of the supplied list of tax rates and return
    the result rounded to one decimal place.
    """
    if not rates:
        raise ValueError("At least one rate must be provided.")
    avg = sum(rates) / len(rates)
    # Round to 1 decimal in the same way the reference answer is formed
    return round(avg, 1)

###########################
# Metadata for agent side #
###########################

__all__ = [
    "list_tracked_years",
    "get_tax_rate_for_year",
    "calculate_average_rate",
]