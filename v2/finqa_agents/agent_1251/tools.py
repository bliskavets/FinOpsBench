import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # default path where the minimal DB is created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Helper: internal function so that SQL is never exposed to the agent directly
# -----------------------------------------------------------------------------

def _fetchone(query: str, params: tuple):
    """Internal helper to run a read-only query and fetch a single row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return row

# -----------------------------------------------------------------------------
# Public tools (these will be exposed to – and callable by – the agent)
# -----------------------------------------------------------------------------

def list_property_categories() -> List[str]:
    """
    Return a list with the names of all property categories present in the database.
    Example usage: list the available asset classes an analyst can further inspect.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM properties ORDER BY name ASC;")
        rows = cur.fetchall()
    finally:
        conn.close()
    return [r[0] for r in rows]


def get_property_details(property_name: str) -> Dict[str, int]:
    """
    Retrieve the quantitative details stored for a given property category.

    Parameters
    ----------
    property_name: str
        The exact name of the property category (case-insensitive match).

    Returns
    -------
    Dict[str, int]
        A dictionary with keys:
          - approximate_number
          - size_sqft
    If the property is not found, an empty dict is returned.
    """
    # Case-insensitive lookup
    row = _fetchone(
        "SELECT approximate_number, size_sqft FROM properties WHERE LOWER(name)=LOWER(?) LIMIT 1;",
        (property_name,),
    )
    if row is None:
        return {}
    return {"approximate_number": row[0], "size_sqft": row[1]}


def calculate_ratio(numerator: int, denominator: int) -> float:
    """
    Compute the ratio between two integer values as a float rounded to two decimals.

    Useful, for instance, to compare square-footage metrics between asset classes.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating a ratio.")
    return round(numerator / denominator, 2)