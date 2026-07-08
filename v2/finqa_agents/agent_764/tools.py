import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)


def fetch_cash_and_equivalents(year: int) -> int:
    """
    Fetch the value of cash and equivalents (expressed in thousands) for the
    given fiscal year.

    Args:
        year (int): The fiscal year to look up (e.g., 2016).

    Returns:
        int: Cash and equivalents for the specified year, in the same units as
             stored in the database (thousands of dollars).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT cash_and_equivalents FROM liquidity_snapshot WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No liquidity snapshot data found for year {year}.")
    return int(row[0])


def calculate_difference(newer_value: int, older_value: int) -> int:
    """
    Calculate the change (delta) between two numeric values.

    The helper is intentionally generic so that an agent must first obtain the
    individual figures via other tools and then perform the arithmetic step
    separately.

    Args:
        newer_value (int): The value for the more recent period.
        older_value (int): The value for the earlier period.

    Returns:
        int: The difference (newer_value - older_value).
    """
    return newer_value - older_value