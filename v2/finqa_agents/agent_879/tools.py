import sqlite3, os
from typing import List

DB_PATH = os.path.join(os.path.dirname(__file__), "synthetic_finance.db")


def _query_single_value(query: str, params: tuple):
    """Internal helper to run a query that is expected to return a single row/column integer value"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("Requested data not found in the database")
    return int(row[0])


def get_doors_for_region_on_date(region: str, as_of_date: str) -> int:
    """
    Given a geographic region name (e.g., "Asia") and a date string in the form YYYY-MM-DD,
    return the number of wholesale segment "doors" (sales outlets) that existed on that date
    for that region.
    """
    query = """
        SELECT doors
        FROM wholesale_doors
        WHERE LOWER(region) = LOWER(?) AND as_of_date = ?
    """
    return _query_single_value(query, (region, as_of_date))


def get_total_doors_on_date(as_of_date: str) -> int:
    """
    Return the company-wide total count of wholesale segment doors that existed on the
    specified date (YYYY-MM-DD).
    """
    query = """
        SELECT doors
        FROM wholesale_doors
        WHERE LOWER(region) = 'total' AND as_of_date = ?
    """
    return _query_single_value(query, (as_of_date,))


def list_available_regions(as_of_date: str) -> List[str]:
    """
    Utility function that returns the list of distinct geographic regions that have a door count
    recorded for the provided date. Regions named 'Total' are excluded from this list.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT region
        FROM wholesale_doors
        WHERE as_of_date = ? AND LOWER(region) <> 'total'
    """,
        (as_of_date,),
    )
    regions = [row[0] for row in cur.fetchall()]
    conn.close()
    return regions
