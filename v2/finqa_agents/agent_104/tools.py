import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # default name used by the db generator


@lru_cache(maxsize=None)
def _get_connection():
    """Lazily create a read-only connection to the synthetic SQLite database."""
    # We open the DB in read-only mode so that tool users cannot modify it.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def get_index_value_on_date(index_name: str, date: str) -> float:
    """
    Return the indexed value (base=100) of the specified market index on the given
    ISO date (YYYY-MM-DD). If the pair is not present an exception is raised.

    Example:
        >>> get_index_value_on_date("NASDAQ Composite", "2010-01-02")
        139.32
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM index_returns
        WHERE index_name = ? AND date = ?
        """,
        (index_name, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for {index_name!r} at {date!r}")
    return float(row[0])


def calculate_return_percentage(initial_value: float, final_value: float) -> float:
    """
    Given an initial and final index value, compute the cumulative return
    percentage (expressed as a decimal). The values must be positive.

    Example:
        >>> calculate_return_percentage(100.0, 139.32)
        0.3932  # 39.32 %
    """
    if initial_value <= 0:
        raise ValueError("initial_value must be positive")
    return (final_value / initial_value) - 1.0


def calculate_profit_from_investment(initial_investment: float, return_percentage: float) -> float:
    """
    Convert a return percentage (decimal form, e.g. 0.25 for 25 %) into a dollar
    profit for the specified principal.

    Example:
        >>> calculate_profit_from_investment(1_000_000, 0.3932)
        393200.0
    """
    return initial_investment * return_percentage


def round_to_nearest_ten_thousand(amount: float) -> int:
    """
    Round the supplied amount to the nearest 10,000 dollars and return it as an
    integer. This mirrors the rounding convention used in the reference report.

    Example:
        >>> round_to_nearest_ten_thousand(393200.0)
        390000
    """
    return int(round(amount / 10_000.0) * 10_000)