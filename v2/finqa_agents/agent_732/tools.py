import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default name used by the DB generator


def _connect():
    """Returns a read-only connection to the synthetic finance database."""
    # SQLite URI with immutable=1 opens DB read-only which is enough for tools.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def get_liability_balance_for_year(year: int) -> int:
    """
   Return the balance (in millions USD) of total liabilities for litigation
    settlements recorded at 31-Dec of the specified year.

    Parameters
    ----------
    year : int
        Calendar year whose year-end balance is requested.

    Returns
    -------
    int
        Balance in millions of USD.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT balance_millions FROM litigation_liability_balances WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Balance for year {year} not found in database")
        return row[0]


def list_available_balance_years() -> List[int]:
    """
   Return a list of years for which year-end balances of litigation-settlement
    liabilities are stored in the database.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM litigation_liability_balances ORDER BY year;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


__all__ = [
    "get_liability_balance_for_year",
    "list_available_balance_years",
]