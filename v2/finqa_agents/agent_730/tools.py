import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################################################
# Helpers
############################################################

def _fetch_one(query: str, params: Tuple):
    """Utility to fetch a single row / single column value from DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No record found for query: %s params=%s" % (query, params))
    return row[0]

############################################################
# Finance domain tools (subset necessary to solve the task)
############################################################

def get_total_consumer_packaging_sales(year: int) -> float:
    """
    Retrieve total Consumer Packaging sales (in millions of USD) for the given year.
    year: e.g. 2014
    Returns: sales value as float (millions of USD)
    """
    query = "SELECT sales_million FROM consumer_packaging_sales WHERE year = ?;"
    return _fetch_one(query, (year,))

def get_regional_consumer_packaging_net_sales(region: str, year: int) -> float:
    """
    Retrieve net sales (in millions of USD) for a specific region within the Consumer Packaging segment.
    region: e.g. "North America"
    year: e.g. 2014
    Returns: net sales value as float (millions of USD)
    """
    query = """
        SELECT net_sales_million
        FROM regional_packaging_sales
        WHERE region = ? AND year = ?;
    """
    return _fetch_one(query, (region, year))

def list_consumer_packaging_regions(year: int = None) -> List[str]:
    """
    Optional helper to list all regions that have consumer packaging data.
    If year is provided, returns regions that have data in that year.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    if year is None:
        cur.execute("SELECT DISTINCT region FROM regional_packaging_sales;")
    else:
        cur.execute("SELECT region FROM regional_packaging_sales WHERE year = ?;", (year,))
    regions = [row[0] for row in cur.fetchall()]
    conn.close()
    return regions
