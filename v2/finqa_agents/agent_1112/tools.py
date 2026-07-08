import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path used by the db generator

# -----------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool)
# -----------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple):
    """Utility to fetch a single cell from the SQLite DB."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None

# -----------------------------------------------------------------------------
# Tool definitions
# -----------------------------------------------------------------------------

def list_years_with_equity_earnings_in_il() -> List[int]:
    """
    Return a list of years for which the Investing & Lending segment has
    recorded earnings for the metric "equity securities". The years are
    returned as integers in ascending order.
    """
    query = (
        "SELECT year FROM earnings e "
        "JOIN segments s ON s.id = e.segment_id "
        "WHERE s.name = ? AND e.metric = ? "
        "ORDER BY year ASC"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, ("investing & lending", "equity securities"))
        return [row[0] for row in cur.fetchall()]


def get_il_equity_earnings_for_year(year: int) -> int:
    """
    Given a year, return the amount (in millions USD) earned from
    "equity securities" by the Investing & Lending segment.
    """
    query = (
        "SELECT amount FROM earnings e "
        "JOIN segments s ON s.id = e.segment_id "
        "WHERE s.name = ? AND e.metric = ? AND e.year = ?"
    )
    value = _fetch_single_value(query, ("investing & lending", "equity securities", year))
    if value is None:
        raise ValueError(f"No equity securities earnings found for year {year} in Investing & Lending segment")
    return value


def max_of_list(values: List[int]) -> int:
    """
    Utility tool that returns the maximum value from a list of integers.
    """
    if not values:
        raise ValueError("Cannot take max of an empty list")
    return max(values)