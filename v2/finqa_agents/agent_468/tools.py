import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple):
    """Internal helper to execute a SELECT that returns a single row / single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the database.")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def get_sour_percentage(year: int) -> int:
    """Return the percentage of U.S. crude oil & condensate production that was
    classified as sour for the specified *year*.

    Allowed years in the current database: 2010, 2011, 2012.
    """
    return int(_fetch_single_value(
        "SELECT percentage FROM us_crude_condensate_sour_pct WHERE year = ?", (year,)
    ))


def subtract(minuend: int, subtrahend: int) -> int:
    """Return the arithmetic difference: *minuend* minus *subtrahend*.

    Example: subtract(5, 3) -> 2
    """
    return minuend - subtrahend


def list_available_years() -> List[int]:
    """Return a list of years for which sour-crude percentage information is present
    in the database. Useful for discovery purposes."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM us_crude_condensate_sour_pct ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years