import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################
# Helper – internal use only
############################

def _fetch_one(query: str, params: Tuple = ()):
    """Internal helper to run a SELECT that is expected to return a single row/column."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

############################
# Public tools – available to the agent
############################

def list_available_business_lines() -> List[str]:
    """
    Return a list with the names of all lines of business that have fleet statistics in the database.

    Example
    -------
    >>> list_available_business_lines()
    ['residential', 'small-container', 'large-container', 'total']
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute("SELECT line_of_business FROM fleet_statistics ORDER BY line_of_business;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_vehicle_count(line_of_business: str) -> int:
    """
    Given a line of business (e.g., "residential"), return the corresponding number of vehicles.

    If the requested line of business does not exist, None is returned.
    """
    return _fetch_one(
        "SELECT number_of_vehicles FROM fleet_statistics WHERE line_of_business = ?;",
        (line_of_business.lower(),),
    )


def compute_ratio(numerator: int, denominator: int, round_to: int = 2) -> float:
    """
    Compute a numeric ratio (numerator / denominator) and round it to ``round_to`` decimal places.

    Parameters
    ----------
    numerator : int
        The dividend.
    denominator : int
        The divisor.  Must not be zero.
    round_to : int, optional
        Number of decimal places to round the result to.  Default is 2.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a ratio.")
    return round(numerator / denominator, round_to)
