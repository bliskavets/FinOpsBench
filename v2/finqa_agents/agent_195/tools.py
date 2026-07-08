import sqlite3
from functools import lru_cache
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Returns a cached read-only SQLite connection to the synthetic database."""
    # Using URI mode to open the DB read-only so tools cannot mutate state unintentionally
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def list_available_balance_sheet_dates() -> List[str]:
    """Return all balance-sheet dates for which operating-loss information is stored.

    The dates are returned as ISO-formatted strings (YYYY-MM-DD) sorted ascending.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT as_of_date FROM operating_loss_summary ORDER BY as_of_date ASC;"
    )
    rows = cur.fetchall()
    return [row[0] for row in rows]


def get_total_nol_billion(as_of_date: str) -> float:
    """Return the total net federal & state operating loss carry-forward (in billions) for the given date.

    Args:
        as_of_date: Balance-sheet date in ISO format (YYYY-MM-DD).
    Returns:
        Float amount representing total NOL in billions.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT total_loss_billion FROM operating_loss_summary WHERE as_of_date = ?;",
        (as_of_date,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No NOL data found for date {as_of_date}")
    return float(row[0])


def get_option_related_nol_billion(as_of_date: str) -> float:
    """Return the portion of the operating loss related to employee stock-option exercises (in billions) for the given date."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT option_related_billion FROM operating_loss_summary WHERE as_of_date = ?;",
        (as_of_date,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No option-related NOL data found for date {as_of_date}")
    return float(row[0])


def calculate_percentage(part: float, whole: float) -> float:
    """Generic calculator that returns the percentage representation of *part* relative to *whole*, rounded to the nearest whole number."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when calculating percentage.")
    return round((part / whole) * 100)
