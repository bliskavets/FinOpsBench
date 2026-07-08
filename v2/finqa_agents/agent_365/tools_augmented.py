import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default name produced by synthetic_db_generator_augmented.py

# -----------------------------------------------------------------------------
# Internal helpers
# -----------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic DB."""
    path = db_path or DB_PATH
    # Attempt read-only URI first (may fail on some SQLite builds)
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        conn = sqlite3.connect(path)
    return conn

# -----------------------------------------------------------------------------
# Core (useful) tools
# -----------------------------------------------------------------------------

def get_gross_operating_lease_payment(year: int, db_path: Optional[str] = None) -> int:
    """
    Retrieve the *gross* operating-lease payment (in millions USD) for the
    specified fiscal year.

    Example usage:
        >>> get_gross_operating_lease_payment(2008)
        350
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT gross_payment_millions
              FROM operating_lease_payments
             WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No gross operating-lease record for year {year}.")
        return row[0]
    finally:
        conn.close()


def get_sublease_income(year: int, db_path: Optional[str] = None) -> int:
    """
    Return the sublease rental income that offsets operating-lease expense for
    the given year (in millions USD).
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT income_millions
              FROM sublease_income
             WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No sublease-income record for year {year}.")
        return row[0]
    finally:
        conn.close()


def compute_net_operating_lease_payment(gross_payment: int, sublease_income: int) -> int:
    """
    Compute net operating-lease payment after sublease offsets.

    Parameters
    ----------
    gross_payment : int
        Gross rental expense (millions USD).
    sublease_income : int
        Rental income from subleases (millions USD) that reduces gross expense.

    Returns
    -------
    int
        Net rental payment (gross – sublease_income).
    """
    return gross_payment - sublease_income


def subtract_values(a: int, b: int) -> int:
    """Utility that returns *a – b* (kept separate to force multi-hop plans)."""
    return a - b

# -----------------------------------------------------------------------------
# Decoy / distracting tools (not required for final answer)
# -----------------------------------------------------------------------------

def get_capital_lease_payment(year: int, db_path: Optional[str] = None) -> int:
    """Return capital-lease payment (irrelevant for the question – distraction)."""
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT payment_millions FROM capital_lease_payments WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No capital-lease payment for year {year}.")
        return row[0]
    finally:
        conn.close()


def add_values(a: int, b: int) -> int:
    """Simple addition utility – included to tempt incorrect arithmetic paths."""
    return a + b