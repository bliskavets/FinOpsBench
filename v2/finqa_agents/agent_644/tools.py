import sqlite3
from pathlib import Path

_DB_PATH = Path("synthetic_finance.db")

#############################################
# Helper (internal – not exposed as a tool) #
#############################################

def _run_query(query: str, params: tuple):
    """Utility wrapper around sqlite3 for single-value selects."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for the provided parameters")
    return row[0]

########################
# Public facing tools. #
########################

def fetch_sites_built(year: int, region_type: str) -> int:
    """
    Retrieve the number of new communications sites that were acquired or
    constructed for a given year and region type.

    Arguments:
        year (int):       Calendar year (e.g., 2010).
        region_type (str): Either "domestic" or "international".

    Returns:
        int: Number of new sites in the specified category.
    """
    query = """
        SELECT sites_built
        FROM site_acquisitions
        WHERE year = ? AND LOWER(region_type) = LOWER(?)
    """
    return int(_run_query(query, (year, region_type)))


def total_sites_built(year: int) -> int:
    """
    Return the total number of new communications sites (domestic + international)
    acquired or constructed for the specified year.

    Under the hood, this function calls `fetch_sites_built` twice—once for the
    domestic figure and once for the international figure—and adds them
    together. Splitting the logic this way deliberately forces multi-hop
    reasoning when an agent tries to compute percentages.
    """
    domestic = fetch_sites_built(year, "domestic")
    international = fetch_sites_built(year, "international")
    return domestic + international
