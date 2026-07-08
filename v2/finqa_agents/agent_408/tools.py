import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # All tools will read from this local SQLite file


def _fetch_value(item: str, year: int) -> Optional[float]:
    """Internal helper to fetch a numeric value for a balance-sheet item in a given year."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM balance_sheet
        WHERE item = ? AND year = ?
        """,
        (item.lower(), year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_total_debt_2013():
    """Return the total debt figure for the fiscal year 2013 (in millions USD)."""
    return _fetch_value("total_debt", 2013)


def get_total_debt_2014():
    """Return the total debt figure for the fiscal year 2014 (in millions USD)."""
    return _fetch_value("total_debt", 2014)


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change between two numeric values.

    The result is returned as a positive/negative float representing the
    percent change from `old_value` to `new_value`.
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    return (new_value - old_value) / old_value * 100.0