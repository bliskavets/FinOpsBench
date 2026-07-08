import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

###############################
# Helper / internal utilities #
###############################

def _fetch_one(query: str, params: Tuple):
    """Utility function to fetch a single row / single column value from the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s" % query)
    return row[0]

###############################
# Exposed tools              #
###############################

def get_available_years() -> List[int]:
    """Return the list of fiscal years for which tax-rate data exists."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM tax_rates ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_statutory_tax_rate(year: int) -> float:
    """Retrieve the statutory tax rate (percentage) for the given year.

    Example:
        >>> get_statutory_tax_rate(2017)
        19.3
    """
    query = "SELECT statutory_rate FROM tax_rates WHERE year = ?;"
    return _fetch_one(query, (year,))


def get_effective_tax_rate(year: int) -> float:
    """Retrieve the overall effective tax rate (percentage) for the given year.

    Example:
        >>> get_effective_tax_rate(2017)
        36.5
    """
    query = "SELECT effective_rate FROM tax_rates WHERE year = ?;"
    return _fetch_one(query, (year,))