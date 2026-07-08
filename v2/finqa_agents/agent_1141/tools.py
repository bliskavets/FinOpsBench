import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location where the generator saves the DB


def _connect(db_path: str = DB_PATH):
    """Internal helper to connect to the SQLite DB."""
    return sqlite3.connect(db_path)


# -----------------------------------------------------------------------------
#                             TOOL DEFINITIONS
# -----------------------------------------------------------------------------

def list_available_years(db_path: str = DB_PATH) -> List[int]:
    """
    Return a list of all fiscal years that exist in the financials database.
    The result is ordered chronologically ascending.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM financials ORDER BY year ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def fetch_revenue_for_year(year: int, db_path: str = DB_PATH) -> int:
    """
    Given a fiscal year, return the recorded revenue for that year.

    Raises
    ------
    ValueError
        If the year is not present in the database.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT revenue FROM financials WHERE year = ?;", (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Year {year} not found in the financials table.")
    return int(row[0])


def compare_revenues(year1: int, year2: int, db_path: str = DB_PATH) -> Tuple[int, int]:
    """
    Utility tool that returns a tuple (higher_year, higher_revenue) comparing the
    revenues of two years supplied. If both years have identical revenues, the
    earlier year is returned.
    """
    rev1 = fetch_revenue_for_year(year1, db_path)
    rev2 = fetch_revenue_for_year(year2, db_path)
    if rev1 >= rev2:
        return year1, rev1
    return year2, rev2
