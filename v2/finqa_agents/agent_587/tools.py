import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn():
    """Internal helper to obtain a read-only SQLite connection."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {_DB_PATH}. Make sure synthetic_db_generator.py has been executed."
        )
    # `uri=True` allows us to open the file in read-only mode with the URI flag.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def get_utr_balance_dec31(year: int) -> int:
    """Return the balance of uncertain tax positions at 31-Dec for the given year.

    Parameters
    ----------
    year : int
        Calendar year of interest (e.g. 2015).

    Returns
    -------
    int
        Balance at 31-Dec expressed in millions of USD.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT balance_dec31_mil FROM utr_balances WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No Dec-31 balance found for year {year}.")
    return row[0]


def get_utr_liability(year: int) -> int:
    """Return the liability for uncertain tax positions disclosed for the year.

    This reflects the amount that would impact the effective tax rate if
    recognized, as stated in the narrative section of the filing.
    Values are expressed in millions of USD.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT liability_mil FROM utr_liabilities WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No liability disclosure found for year {year}.")
    return row[0]


def list_years_with_utr_data() -> list[int]:
    """Return a sorted list of years for which both balance and liability data exist."""
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT b.year
            FROM utr_balances b
            INNER JOIN utr_liabilities l ON b.year = l.year
            ORDER BY b.year;
            """
        )
        years = [row[0] for row in cur.fetchall()]
    return years