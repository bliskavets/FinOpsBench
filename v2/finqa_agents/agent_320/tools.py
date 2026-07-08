import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Internal helper to open a read-only connection to the SQLite DB."""
    # SQLite URI for read-only mode. The "file:" prefix with immutable=1 prevents
    # accidental writes through the tool layer.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
#                             PUBLIC TOOL FUNCTIONS
# ---------------------------------------------------------------------------

def list_available_backlog_years() -> List[int]:
    """
    Return a list of all years for which a year-end backlog figure is stored in
    the finance database.  The years are returned in ascending order.
    Example
    -------
    >>> list_available_backlog_years()
    [2013, 2014, 2015]
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM backlog_year_end ORDER BY year ASC;")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_backlog_at_year_end(year: int) -> int:
    """
    Retrieve the backlog (in millions) recorded at the end of a given *year*.

    Parameters
    ----------
    year : int
        The calendar year for which the backlog figure is requested. Must be a
        year that exists in the database (use `list_available_backlog_years` to
        discover them).

    Returns
    -------
    int
        Backlog at year-end expressed in millions of dollars.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT backlog_million FROM backlog_year_end WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No backlog data found for year {year}.")
    return int(row[0])


def average(values: List[int]) -> float:
    """
    Compute the arithmetic mean of a list of numeric values.

    The average is returned as a float; callers can convert to `int` if desired.
    """
    if not values:
        raise ValueError("Cannot take average of an empty list.")
    return sum(values) / len(values)


# A registry that smol-agents can auto-discover (optional but convenient)
__all__ = [
    "list_available_backlog_years",
    "get_backlog_at_year_end",
    "average",
]
