import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path used by generators


def _get_connection():
    """Helper to create a read-only sqlite connection to the synthetic database."""
    # The URI query parameter mode=ro will open the DB in read-only mode.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def list_available_years() -> List[int]:
    """
    Return a sorted list of years for which a total impact value is stored.
    The agent can use this to discover what years can be queried.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM total_impact ORDER BY year;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_total_impact_for_year(year: int) -> int:
    """
    Given a year, return the total impact for that year (in millions).

    Args:
        year: Four-digit integer year (e.g., 2015).

    Returns:
        The impact value as an integer representing millions of dollars.

    Raises:
        ValueError: if the requested year is not present in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT impact FROM total_impact WHERE year = ?;", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No total impact record found for year {year}")
        return row[0]


__all__ = [
    "list_available_years",
    "get_total_impact_for_year",
]