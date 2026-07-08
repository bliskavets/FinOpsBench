import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _connect(db_path: str = DB_PATH):
    """Internal helper to create a read-only connection to the SQLite DB."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Lease payment tools
# ---------------------------------------------------------------------------

def list_lease_payment_periods_starting_after(year: int, db_path: str = DB_PATH) -> List[str]:
    """
    Return a list of period labels (e.g. "2023 - thereafter") whose *start_year* is
    strictly greater than the supplied `year`.

    Parameters
    ----------
    year : int
        The year to compare against.  All periods that begin after this year are
        returned.
    db_path : str, optional
        Path to the SQLite database.  Defaults to the canonical synthetic DB.
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT period
            FROM lease_future_payments
            WHERE start_year > ? AND period != 'total'
            ORDER BY start_year;
            """,
            (year,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_lease_payment_amount(period: str, db_path: str = DB_PATH) -> float:
    """
    Return the dollar amount (in millions) of future minimum rental payments for
    the given `period` label.

    Example
    -------
    >>> get_lease_payment_amount("2023 - thereafter")
    771.0
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM lease_future_payments
            WHERE period = ?;
            """,
            (period,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError(f"Unknown lease payment period: {period}")
        return float(result[0])
    finally:
        conn.close()


def get_total_future_lease_payments(db_path: str = DB_PATH) -> float:
    """
    Return the *total* future minimum rental payments amount (in millions).
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM lease_future_payments
            WHERE period = 'total';
            """
        )
        result = cur.fetchone()
        if result is None:
            raise RuntimeError("Total future lease payments not found in DB.")
        return float(result[0])
    finally:
        conn.close()