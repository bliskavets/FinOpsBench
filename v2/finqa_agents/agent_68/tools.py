import sqlite3
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to obtain a read-only connection to the sqlite database."""
    path = db_path or _DB_PATH
    return sqlite3.connect(path)


# ------------------------- PUBLIC TOOLS ------------------------- #

def carrying_amount_millions(year: int, db_path: Optional[str] = None) -> int:
    """
    Retrieve the carrying amount (in millions of dollars) that was reported on the
    consolidated balance sheet for a given year (e.g., 2007, 2008).

    Parameters
    ----------
    year : int
        The fiscal year of interest.
    db_path : str, optional
        Path to the sqlite database. If omitted, the default generated database
        (``synthetic_finance.db``) is used.

    Returns
    -------
    int
        The carrying amount in millions of dollars for the requested year.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM carrying_amounts WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No carrying amount found for year {year}.")
        return int(row[0])


def difference_in_millions(value_later_year: int, value_earlier_year: int) -> int:
    """
    Calculate the year-over-year change in a monetary metric expressed in millions.
    The result is computed as ``value_later_year - value_earlier_year``.

    This utility exists to require an explicit arithmetic operation rather than
    allowing the agent to infer the difference implicitly.

    Parameters
    ----------
    value_later_year : int
        The metric value for the later year (e.g., 2008).
    value_earlier_year : int
        The metric value for the earlier year (e.g., 2007).

    Returns
    -------
    int
        The arithmetic difference in millions of dollars (can be negative).
    """
    return value_later_year - value_earlier_year


def list_years_available(db_path: Optional[str] = None) -> List[int]:
    """
    Provide a sorted list of fiscal years for which carrying-amount information is
    stored in the database. This helper may or may not be useful for a particular
    query, but it gives the agent a way to discover valid years instead of
    hard-coding them.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM carrying_amounts ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]