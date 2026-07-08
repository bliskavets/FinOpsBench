import sqlite3
from typing import Union

# Path to the database.  In the evaluation harness this file will be created by
# `synthetic_db_generator.py` before the agent is executed.
DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Internal helper to run a SELECT that should return exactly one row
    and one column.  The returned value is cast to the original SQLite type.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No result found for the given parameters.")
        return row[0]


# ---------------------------------------------------------------------------
# Public tool definitions
# ---------------------------------------------------------------------------

def get_unvested_award_count(year: int) -> int:
    """Return the number of restricted stock awards that were still unvested
    at the specified year-end (December 31 of the given year).
    Example: get_unvested_award_count(2009) → 1441499
    """
    query = """
        SELECT unvested_awards
          FROM restricted_stock_awards
         WHERE year_end = ?
    """
    return int(_fetch_single_value(query, (year,)))


def get_weighted_average_fair_value(year: int) -> float:
    """Return the weighted-average grant-date fair value (USD per award)
    for the restricted stock awards that remained unvested at the specified
    year-end.  Example: get_weighted_average_fair_value(2009) → 44.89
    """
    query = """
        SELECT weighted_avg_fair_val
          FROM restricted_stock_awards
         WHERE year_end = ?
    """
    return float(_fetch_single_value(query, (year,)))


def multiply_numbers(a: Union[int, float], b: Union[int, float]) -> float:
    """Multiply two numbers and return the product as a float.  This helper
    exists to encourage agents to perform an additional reasoning step rather
    than doing the arithmetic entirely in-prompt.
    """
    return float(a) * float(b)
