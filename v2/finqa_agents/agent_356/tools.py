import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_one(query: str, params: tuple) -> Optional[int]:
    """Internal helper to run a SELECT that is expected to return a single row/column"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_collateral_or_termination_payment(year: int, notch_level: int) -> int:
    """
    Return the additional collateral or termination payment (in millions) that could have been
    called at the reporting date by counterparties for the given calendar *year* if the firm's
    long-term credit rating were downgraded by *notch_level* steps.

    Parameters
    ----------
    year : int
        Calendar year end (e.g., 2012 or 2013).
    notch_level : int
        Downgrade severity in rating notches. Use 1 for a one-notch downgrade and 2 for a
        two-notch downgrade.

    Returns
    -------
    int
        Payment amount in millions of USD.
    """
    query = (
        "SELECT payment_millions FROM downgrade_payments "
        "WHERE year = ? AND notch_level = ?"
    )
    result = _fetch_one(query, (year, notch_level))
    if result is None:
        raise ValueError(
            f"No payment data found for year {year} and notch level {notch_level}."
        )
    return result


def list_all_years_with_available_downgrade_data() -> List[int]:
    """Return a sorted list of distinct years for which downgrade collateral data exists."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM downgrade_payments ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years