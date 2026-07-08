import sqlite3
from functools import lru_cache
from typing import Literal, Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------
# Low-level helper to open DB
# ---------------------------

def _get_connection():
    """Return a cached sqlite connection to the synthetic database."""
    # Using a simple LRU cache to reuse the same connection object between calls
    @lru_cache(maxsize=1)
    def _connect():
        return sqlite3.connect(DB_PATH)

    return _connect()

# ------------------------------------------------------
# Public tools exposed to the future reasoning agent
# ------------------------------------------------------

def get_fair_value_derivative_receivables(year: int) -> float:
    """
    Retrieve the fair value (in USD billions) of derivative receivables for a
    given fiscal year.

    Args:
        year (int): The fiscal year of interest (e.g. 2018).

    Returns:
        float: Fair value reported on the consolidated balance sheet in
               billions of USD.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT fair_value_billion FROM derivative_receivables WHERE year = ?""",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No fair value stored for year {year}.")
    return float(row[0])


def compare_two_numbers(first: Union[int, float], second: Union[int, float]) -> Literal["greater", "less", "equal"]:
    """
    Compare two numeric values.

    Args:
        first:  The first numeric value.
        second: The second numeric value.

    Returns:
        Literal["greater", "less", "equal"]
            - "greater" if first > second
            - "less"    if first < second
            - "equal"   if first == second
    """
    if first > second:
        return "greater"
    if first < second:
        return "less"
    return "equal"