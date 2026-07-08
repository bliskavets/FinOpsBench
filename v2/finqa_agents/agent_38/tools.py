import os
import sqlite3
from typing import Optional

_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_conn(db_path: Optional[str] = None):
    """Internal helper that returns a connection to the SQLite database.
    The location can be overridden via the SYNTHETIC_FINANCE_DB env variable or by
    passing a db_path argument (used mainly for testing).
    """
    path = db_path or _DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{path}'. Make sure you have run the "
            f"synthetic_db_generator.py script first."
        )
    return sqlite3.connect(path)


# ------------------------- PUBLIC TOOLS BELOW ------------------------- #

def get_yearly_repurchase_total(year: int) -> int:
    """Return the total number of shares the company repurchased in the given year.

    Parameters
    ----------
    year : int
        Four-digit calendar year (e.g., 2014).

    Returns
    -------
    int
        Total shares repurchased in *that* year.
    """
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT total_shares FROM repurchase_summary_yearly WHERE year = ?;""", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No yearly repurchase information found for year {year}.")
        return row[0]


def get_monthly_repurchase_shares(year: int, month: int) -> int:
    """Return the number of shares repurchased in a specific month of a given year.

    Parameters
    ----------
    year : int
        Four-digit calendar year (e.g., 2014).
    month : int
        Calendar month number (1=Jan … 12=Dec).

    Returns
    -------
    int
        Shares repurchased in the specified month.
    """
    if month < 1 or month > 12:
        raise ValueError("month argument must be between 1 (January) and 12 (December)")

    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares
            FROM repurchase_monthly
            WHERE year = ? AND month = ?;
            """,
            (year, month),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No monthly repurchase data found for year {year} and month {month}."
            )
        return row[0]


__all__ = [
    "get_yearly_repurchase_total",
    "get_monthly_repurchase_shares",
]