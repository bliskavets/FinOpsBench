import sqlite3
from functools import lru_cache
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator


@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached SQLite connection to the synthetic finance DB."""
    return sqlite3.connect(_DB_PATH)


def get_category_balance(category: str, date: str) -> float:
    """Return the balance for a given category (e.g., "level 3") on a specific ISO date (YYYY-MM-DD).

    Example usage:
        >>> get_category_balance("level 3", "2018-01-01")
        278.0
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT balance FROM balances
               WHERE lower(category)=lower(?) AND date=?;""",
        (category, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No balance found for category '{category}' on {date}")
    return float(row[0])


def list_category_dates(category: str) -> List[str]:
    """Return a sorted list of ISO dates for which a balance exists for the given category."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT date FROM balances WHERE lower(category)=lower(?) ORDER BY date;""",
        (category,),
    )
    return [row[0] for row in cur.fetchall()]


def compute_percentage_change(start_balance: float, end_balance: float) -> float:
    """Compute percentage change from start_balance to end_balance.

    A negative result indicates a decrease. For the example question, passing
    start_balance=278 and end_balance=230 returns approximately -17.266…
    """
    if start_balance == 0:
        raise ZeroDivisionError("start_balance cannot be zero when computing percentage change")
    return ((end_balance - start_balance) / start_balance) * 100.0
