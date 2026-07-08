import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"


def _connect():
    """Create a read-only connection to the SQLite DB (will be created beforehand)."""
    # Using URI with mode=ro to be safe. If not supported, fall back to normal connect.
    try:
        return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)


def list_debt_maturity_years() -> List[int]:
    """
    Return a sorted list of all calendar years for which annual long-term debt
    maturity data exists in the synthetic finance database.
    This is useful for discovering the time span covered by the dataset before
    fetching individual values.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT year FROM long_term_debt_maturities ORDER BY year ASC;")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_debt_maturity_amount(year: int) -> int:
    """
    Given a calendar year, return the annual long-term debt maturity amount
    (already expressed in thousands of dollars) for that year.

    If the year is not present in the database, a ValueError is raised.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_in_thousands FROM long_term_debt_maturities WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No debt maturity data found for year {year}.")
    return row[0]


__all__ = [
    "list_debt_maturity_years",
    "get_debt_maturity_amount",
]