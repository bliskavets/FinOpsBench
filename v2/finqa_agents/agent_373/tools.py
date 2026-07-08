import sqlite3
from functools import lru_cache
from typing import Union

DB_PATH = "synthetic_finance.db"  # All tools assume the DB is already generated at this path.


@lru_cache(maxsize=None)
def _get_connection():
    """Cached connection helper so multiple tool calls reuse the same DB handle."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_cumulative_return(entity: str, date: str) -> float:
    """Return the cumulative total share-owners return for a given entity on a specific date.

    Parameters
    ----------
    entity : str
        The exact name of the market entity (e.g., "united parcel service inc .").
    date : str
        The date string in the same format that appears in the filings (e.g., "12/31/2014").

    Returns
    -------
    float
        The cumulative return figure. Example: 223.79.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cumulative_return
        FROM returns
        WHERE LOWER(entity) = LOWER(?) AND date = ?
        """,
        (entity, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No cumulative return found for entity '{entity}' on '{date}'.")
    return float(row[0])


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def calculate_difference(minuend: Union[int, float], subtrahend: Union[int, float]) -> float:
    """Return the arithmetic difference between two numeric values (minuend - subtrahend).

    This is a generic math helper that lets an agent combine separate pieces of
    information retrieved via other tools.
    """
    return round(float(minuend) - float(subtrahend), 2)


# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def format_as_percentage(value: Union[int, float]) -> str:
    """Format a numeric value as a percentage string with two decimal places.

    Example: 18.736 -> "18.74%"
    """
    return f"{float(value):.2f}%"


__all__ = [
    "get_cumulative_return",
    "calculate_difference",
    "format_as_percentage",
]