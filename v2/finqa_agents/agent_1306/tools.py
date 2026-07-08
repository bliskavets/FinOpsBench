import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Internal helper to get a SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


def list_years_with_diluted_share_data() -> List[int]:
    """
    Return a list of the years for which we have weighted-average diluted share
    information available.

    Returns
    -------
    List[int]
        All years (as integers) present in the database table
        `weighted_avg_shares_diluted`, sorted in ascending order.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM weighted_avg_shares_diluted ORDER BY year ASC")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_weighted_avg_diluted_shares(year: int) -> Union[float, None]:
    """
    Retrieve the weighted average common shares outstanding for diluted
    computations for the given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2014).

    Returns
    -------
    float or None
        The number of shares (in millions) for the requested year.  If the year
        is not found, returns ``None``.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT diluted_shares_millions FROM weighted_avg_shares_diluted WHERE year = ?",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
