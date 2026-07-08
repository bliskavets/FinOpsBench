import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Internal helper to obtain a read-only connection to the synthetic DB."""
    return sqlite3.connect(DB_PATH)


def get_available_years_for_item(item_name: str) -> List[int]:
    """
    Return a sorted list of fiscal years for which the specified item is
    reported in the synthetic finance database.

    Parameters
    ----------
    item_name : str
        Name of the line-item exactly as stored in the database
        (e.g. "foreign currency translation adjustment").

    Returns
    -------
    List[int]
        Sorted list of years, in ascending order, for which the item is present.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT year
        FROM intangible_assets
        WHERE item = ?
        ORDER BY year ASC;
        """,
        (item_name,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_item_amount_for_year(item_name: str, year: int) -> Optional[int]:
    """
    Retrieve the amount (in thousands) for the specified item and fiscal year.

    Parameters
    ----------
    item_name : str
        Name of the line-item exactly as stored in the database.
    year : int
        Fiscal year of interest.

    Returns
    -------
    Optional[int]
        The amount expressed in thousands. Returns None if no record exists.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM intangible_assets
        WHERE item = ? AND year = ?;
        """,
        (item_name, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row is not None else None