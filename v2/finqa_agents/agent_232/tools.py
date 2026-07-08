import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def get_net_revenue_for_year(year: int, db_path: str = DB_PATH) -> Optional[int]:
    """Return net revenue (in millions) for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2016).
    db_path : str, optional
        Path to the SQLite finance database. Defaults to `synthetic_finance.db`.

    Returns
    -------
    Optional[int]
        Net revenue in millions for the given year, or None if the year is not found.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM net_revenue_by_year WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def calculate_difference(later_value: int, earlier_value: int) -> int:
    """Compute the year-over-year difference between two revenue figures.

    The function simply subtracts `earlier_value` from `later_value` so that a
    negative result indicates a decrease.
    """
    return later_value - earlier_value