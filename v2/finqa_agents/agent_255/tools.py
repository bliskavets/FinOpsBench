import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # the path used by synthetic_db_generator.py

###############################
# Helper for DB interaction  ##
###############################

def _fetch_single_value(query: str, params: tuple) -> Union[float, None]:
    """Internal helper that fetches a single numeric value from the DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]
    finally:
        conn.close()

########################################
# Public, agent-facing tool functions  #
########################################

def get_segment_revenue(year: int, segment: str) -> float:
    """
    Return the revenue for a specific segment and year (in millions of USD).

    Parameters
    ----------
    year : int
        The fiscal year of interest, e.g. 2012.
    segment : str
        The revenue segment, e.g. "e&p", "osm", "ig", or "total".
    """
    query = """
        SELECT amount
        FROM revenue_by_segment
        WHERE year = ? AND LOWER(segment) = LOWER(?)
    """
    value = _fetch_single_value(query, (year, segment))
    if value is None:
        raise ValueError(f"No revenue entry for segment '{segment}' and year {year}.")
    return value

def list_available_segments(year: int) -> list:
    """
    Return a list of all segments for which revenue data exists in the given year.

    While not strictly necessary to obtain the final answer, this function
    allows an agent to discover valid segment names before calling
    `get_segment_revenue`.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT segment FROM revenue_by_segment WHERE year = ? ORDER BY segment", (year,)
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

def get_total_revenue(year: int) -> float:
    """
    Convenience helper that returns the company-wide total revenue for the
    specified year.

    This is equivalent to `get_segment_revenue(year, "total")` but spares the
    agent from having to know that the aggregate row is named "total" in the
    database.
    """
    return get_segment_revenue(year, "total")