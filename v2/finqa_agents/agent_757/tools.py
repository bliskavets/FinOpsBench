import sqlite3
from pathlib import Path

_DB_PATH = Path("synthetic_finance.db")


def _ensure_connection():
    """Internal helper that opens a read-only connection to the synthetic
    finance database.
    A single connection per module import is reused to avoid overhead.
    """
    global _CONN
    try:
        _CONN
    except NameError:
        if not _DB_PATH.exists():
            raise FileNotFoundError(
                f"Expected SQLite database at '{_DB_PATH.absolute()}', but it was not found. "
                "Have you run synthetic_db_generator.py?"
            )
        # URI with immutable=1 opens the DB in read-only mode (SQLite ≥3.22)
        _CONN = sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)
        _CONN.row_factory = sqlite3.Row
    return _CONN


def get_purchased_common_shares(year: int) -> float:
    """
    Retrieve the amount (in millions) of common shares the company purchased
    during the specified fiscal year.

    Args:
        year (int): Fiscal year to query (e.g., 2018).

    Returns:
        float: Number of common shares purchased (in millions).
    """
    conn = _ensure_connection()
    cur = conn.execute(
        "SELECT purchased_millions FROM common_share_activity WHERE year = ?",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No purchase data found for fiscal year {year}.")
    return row["purchased_millions"]


def get_reissued_common_shares(year: int) -> float:
    """
    Retrieve the amount (in millions) of treasury/common shares that were
    re-issued during the specified fiscal year.

    Args:
        year (int): Fiscal year to query (e.g., 2018).

    Returns:
        float: Number of shares re-issued (in millions).
    """
    conn = _ensure_connection()
    cur = conn.execute(
        "SELECT reissued_millions FROM common_share_activity WHERE year = ?",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No re-issue data found for fiscal year {year}.")
    return row["reissued_millions"]