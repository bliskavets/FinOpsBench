import os
import sqlite3
from typing import List

# Default database path; can be overridden by setting the environment variable
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetch_one(query: str, params: tuple):
    """Internal helper to execute a SELECT that should return exactly one row/column."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the synthetic finance database.")
        return row[0]
    finally:
        conn.close()


# ------------------------- Public tools ------------------------- #

def get_index_value_for_year(index_name: str, year: int) -> float:
    """
    Retrieve the dollar value for a specific market index at the end of a given fiscal year.

    Args:
        index_name: Full name of the market index (case-insensitive).
        year: Four-digit fiscal year (e.g., 2011, 2016).

    Returns:
        Dollar value (float) recorded for the index in that year.
    """
    query = (
        "SELECT value FROM index_values WHERE LOWER(index_name) = LOWER(?) AND year = ? LIMIT 1;"
    )
    return _fetch_one(query, (index_name, year))


def get_index_values_in_range(index_name: str, start_year: int, end_year: int) -> List[float]:
    """
    Return a list with all yearly values for an index between two inclusive years, ordered chronologically.

    Useful when the caller needs multiple data points to perform its own computation.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM index_values
            WHERE LOWER(index_name) = LOWER(?) AND year BETWEEN ? AND ?
            ORDER BY year ASC;
            """,
            (index_name, start_year, end_year),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError("Requested range not found for given index.")
        return [r[0] for r in rows]
    finally:
        conn.close()


def calculate_percentage_return(initial_value: float, final_value: float) -> float:
    """
    Compute the percentage return given an initial and a final dollar value.

    Formula: (final - initial) / initial * 100
    """
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when calculating return.")
    return (final_value - initial_value) / initial_value * 100


__all__ = [
    "get_index_value_for_year",
    "get_index_values_in_range",
    "calculate_percentage_return",
]