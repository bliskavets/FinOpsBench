import sqlite3
from typing import List
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper routine (internal use only)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Utility to run a SELECT that must return a single row / single column."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} does not exist. Did you run synthetic_db_generator.py first?"
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results for the supplied parameters.")
        return row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def get_total_industrial_packaging_sales(year: int) -> float:
    """
    Retrieve the total Industrial Packaging net sales for the specified year, expressed in
    billions of US dollars.

    Example:
        >>> get_total_industrial_packaging_sales(2013)
        14.8
    """
    query = (
        "SELECT total_sales_billion FROM industrial_packaging_sales "
        "WHERE year = ?;"
    )
    return float(_fetch_one(query, (year,)))


def list_industrial_packaging_regions(year: int) -> List[str]:
    """
    Return a list of regions for which Industrial Packaging sales data are available in the
    given year.

    This can be useful when the caller first wants to explore which regions exist before
    querying an individual region's sales number.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file {DB_PATH} does not exist. Did you run synthetic_db_generator.py first?"
        )
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "SELECT region FROM industrial_packaging_sales_by_region WHERE year = ?;",
            (year,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_industrial_packaging_sales_by_region(year: int, region: str) -> float:
    """
    Retrieve Industrial Packaging net sales for a specific region and year, expressed
    in billions of US dollars.

    The region match is case-insensitive.

    Example:
        >>> get_industrial_packaging_sales_by_region(2013, "North America")
        12.5
    """
    query = (
        "SELECT sales_billion FROM industrial_packaging_sales_by_region "
        "WHERE year = ? AND LOWER(region) = LOWER(?);"
    )
    return float(_fetch_one(query, (year, region)))

__all__ = [
    "get_total_industrial_packaging_sales",
    "list_industrial_packaging_regions",
    "get_industrial_packaging_sales_by_region",
]