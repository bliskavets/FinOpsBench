import os
import sqlite3
from typing import List, Dict, Any

"""
A lightweight collection of tools that give structured access to the synthetic
finance database.  All tools are deliberately kept very granular so that an
agent has to combine several of them in order to solve even a seemingly simple
question (multi-hop reasoning).

Every tool opens the database in **read-only** mode and closes it right after
executing the query so that the state cannot be mutated by accident.

Environment variable ``SYNTHETIC_DB_PATH`` can be set to point to the SQLite
file.  Falls back to ``./synthetic_finance.db`` when unset.
"""

def _get_db_path() -> str:
    """Return the file system path of the SQLite DB."""
    return os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# Low-level helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(sql: str, params: tuple = ()) -> Any:
    """Run a SQL query expected to return a single cell and return that value."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query: %s with params %s" % (sql, params))
    return row[0]


def _fetch_all(sql: str, params: tuple = ()) -> List[tuple]:
    """Run a SQL query and return all rows."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def list_years(start_year: int, end_year: int) -> List[int]:
    """Return a list of consecutive years *inclusive* from ``start_year`` to ``end_year``.

    Example
    -------
    >>> list_years(2004, 2006)
    [2004, 2005, 2006]
    """
    if start_year > end_year:
        raise ValueError("start_year must not be greater than end_year")
    return list(range(start_year, end_year + 1))


def get_segment_id(segment_name: str) -> int:
    """Return the internal numeric identifier of a business segment.

    This id can later be used in other helper tools that accept either the
    textual segment name or the id.  Fails if the segment does not exist in the
    database.
    """
    sql = "SELECT id FROM segments WHERE name = ?"
    return int(_fetch_one(sql, (segment_name,)))


def get_operating_profit(segment_name: str, year: int) -> int:
    """Return operating profit (in USD millions) for the given segment & year.

    Parameters
    ----------
    segment_name : str
        The exact name of the segment, e.g. ``"Space Systems"``.
    year : int
        Calendar year.
    """
    sql = (
        "SELECT operating_profit "
        "FROM operating_results "
        "WHERE segment_id = (SELECT id FROM segments WHERE name = ?) "
        "  AND year = ?"
    )
    return int(_fetch_one(sql, (segment_name, year)))


def compute_average(numbers: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers.

    The result is returned **without rounding** so that an agent can decide how
    to post-process it (round, floor, etc.).  The caller must supply at least
    one number.
    """
    if not numbers:
        raise ValueError("numbers list is empty")
    return sum(numbers) / len(numbers)
