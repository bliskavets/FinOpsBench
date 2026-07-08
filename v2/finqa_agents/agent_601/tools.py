import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

############################################################
# Low-level, private helpers (NOT exposed as tools)        #
############################################################

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached SQLite connection to the finance DB."""
    return sqlite3.connect(DB_PATH)


def _query_single_value(sql: str, params: tuple = ()):  # noqa: ANN001
    """Run a query that is expected to return a single cell and return it as an int."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None or row[0] is None:
        raise ValueError("No data returned for query")
    return int(row[0])

############################################################
# Public tools available for the agent                    #
############################################################

def fetch_non_vested_awards(year: int) -> int:  # type: ignore
    """
    Retrieve the number of non-vested performance awards (in thousands of shares)
    that were outstanding at the END of the given fiscal year.

    Example usage:
        >>> fetch_non_vested_awards(2013)
        381
    """
    sql = "SELECT non_vested_awards_thousand FROM performance_awards_yearly WHERE year = ?"
    return _query_single_value(sql, (year,))


def compute_percentage_change(initial_value: int, final_value: int) -> str:  # type: ignore
    """
    Given two numeric values, compute the percentage change from the first to the second
    and return it as a string with one decimal place followed by the percent sign.

    A decrease will be represented by a negative percentage.

    Example:
        >>> compute_percentage_change(509, 381)
        '-25.1%'
    """
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero when computing percentage change.")
    change = (final_value - initial_value) / initial_value * 100.0
    return f"{round(change, 1)}%"

__all__ = [
    "fetch_non_vested_awards",
    "compute_percentage_change",
]