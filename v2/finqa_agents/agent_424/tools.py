import os
import sqlite3
from statistics import mean

# Path to the SQLite database. Can be overridden via environment variable for flexibility in tests.
_DB_PATH = os.environ.get("SYNTH_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Internal helper to obtain a read-only SQLite connection to the synthetic finance database."""
    # Using uri enables opening DB in read-only mode which is safer for tool usage.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ------------------------------- PUBLIC TOOLS -------------------------------- #

def list_years_in_range(start_year: int, end_year: int):
    """
    Return an ordered list of fiscal years for which undistributed earnings data
    exist in the database between *start_year* and *end_year* (inclusive).
    Example:
        >>> list_years_in_range(2010, 2012)
        [2010, 2011, 2012]
    """
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")

    query = """
        SELECT year FROM undistributed_earnings
        WHERE year BETWEEN ? AND ?
        ORDER BY year ASC;
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (start_year, end_year))
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_earnings_for_year(year: int):
    """
    Retrieve the undistributed earnings (in millions) for the specified *year*.
    Raises ValueError if the year is not present in the database.
    Example:
        >>> get_earnings_for_year(2011)
        416.4
    """
    query = "SELECT earnings_million FROM undistributed_earnings WHERE year = ?;"
    with _get_connection() as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not found in undistributed_earnings table.")
    return row[0]


def compute_average_millions(values):
    """
    Compute the arithmetic mean of the numbers contained in *values* and return
    the result rounded to one decimal place (as a float).
    Example:
        >>> compute_average_millions([386.5, 416.4])
        401.5
    """
    if not values:
        raise ValueError("List of values is empty; cannot compute average.")
    return round(mean(values), 1)
