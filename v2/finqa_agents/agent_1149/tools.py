import sqlite3
from functools import lru_cache
from typing import List

_DB_PATH = "synthetic_finance.db"


@lru_cache(maxsize=None)
def _get_connection():
    """Returns a cached connection to the local SQLite DB."""
    return sqlite3.connect(_DB_PATH)


def list_year_end_dates() -> List[str]:
    """
    Return all distinct year-end dates that exist in the database, sorted chronologically.

    Example
    -------
    >>> list_year_end_dates()
    ['2012-12-31', '2013-12-31', '2014-12-31', ...]
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT date FROM total_return ORDER BY date ASC;")
    rows = cur.fetchall()
    # rows is list of tuples [(date,), ...]
    return [r[0] for r in rows]


def fetch_total_return(entity: str, date: str) -> float:
    """
    Fetch the total return index value for a given entity on a specific date.

    Parameters
    ----------
    entity : str
        Name of the entity, e.g., "peer group".
    date : str
        ISO date string, e.g., "2014-12-31".

    Returns
    -------
    float
        Total return value (assuming $100 invested at baseline).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT total_value FROM total_return WHERE entity = ? AND date = ?;""",
        (entity, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for entity '{entity}' on '{date}'")
    return float(row[0])


__all__ = [
    "list_year_end_dates",
    "fetch_total_return",
]