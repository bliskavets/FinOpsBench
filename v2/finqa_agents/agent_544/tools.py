import os
import sqlite3
from functools import lru_cache

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Return a read-only sqlite3 connection to the synthetic finance DB."""
    # Use uri so the file is opened read-only – avoids accidental writes by an agent
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


@lru_cache(maxsize=None)
def _cached_query(year: int, metric: str) -> float:
    """Internal helper that fetches *amount* for a given (year, metric) pair."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM securities_financing
        WHERE year = ? AND lower(metric) = lower(?)
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No entry for year={year}, metric='{metric}'.")
    return float(row[0])


def get_metric_amount(year: int, metric_name: str) -> float:
    """Retrieve the amount (in millions) for a specific *metric_name* and *year*.

    Example usage:
        >>> get_metric_amount(2010, "securities borrowed")
        123587.0
    """
    return _cached_query(year, metric_name)


def calculate_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Return *numerator / denominator* rounded to *decimals* decimal places.

    Parameters
    ----------
    numerator : float
        The value on the top of the fraction.
    denominator : float
        The value on the bottom of the fraction.  Must not be zero.
    decimals : int, optional
        How many decimal places to include in the rounded result (default=2).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a ratio.")
    return round(numerator / denominator, decimals)
