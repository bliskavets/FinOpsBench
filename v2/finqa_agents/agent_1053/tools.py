import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # all helper tools assume the DB is created at this path

############################
# Helper (internal) method #
############################

def _fetch_one(query: str, params: Tuple = ()):
    """Internal helper to fetch a single value from the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no results: %s with params %s" % (query, params))
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper to fetch all rows for a query."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###########################
# Public tool interfaces  #
###########################

def list_reported_years() -> List[int]:
    """
    Retrieve all fiscal years for which interest-related information is stored.
    Returns them ordered from newest to oldest.
    """
    rows = _fetch_all("SELECT year FROM interest_financing ORDER BY year DESC")
    return [r[0] for r in rows]


def interest_incurred_by_year(year: int) -> float:
    """
    Given a fiscal year (e.g., 2015) return the value of "interest incurred" (in millions USD).
    Raises ValueError if the year is not present.
    """
    value = _fetch_one(
        "SELECT interest_incurred FROM interest_financing WHERE year = ?", (year,)
    )
    return float(value)

# Additional utility tool (not strictly needed but can mislead an agent if mis-used)

def capitalized_interest_by_year(year: int) -> float:
    """
    Return the amount of capitalized interest for a given year. Provided for completeness.
    """
    value = _fetch_one(
        "SELECT capitalized_interest FROM interest_financing WHERE year = ?", (year,)
    )
    return float(value)
