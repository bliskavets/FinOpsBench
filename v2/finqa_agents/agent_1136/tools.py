import sqlite3
from typing import Optional

# Default location of the sqlite database that synthetic_db_generator.py creates.
DB_FILE = "synthetic_finance.db"


def _query_single_int(sql: str, params: tuple) -> Optional[int]:
    """Internal helper to run a SELECT that is expected to return a single
    integer value (or None).
    """
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# -----------------------------------------------------------------------------
# Public tools
# -----------------------------------------------------------------------------

def get_translation_adjustment(year: int) -> int:
    """Return the foreign currency translation adjustment for the given year.

    Args:
        year: Four-digit fiscal year (e.g., 2011).
    Returns:
        The signed integer amount of the foreign currency translation adjustment
        recorded for that year (in thousands).
    """
    result = _query_single_int(
        "SELECT translation_adjustment FROM currency_translation WHERE year = ?",
        (year,),
    )
    if result is None:
        raise ValueError(f"No data for year {year} found in database")
    return result


def get_income_tax_translation_effect(year: int) -> int:
    """Return the income tax effect relating to translation adjustments for
    undistributed foreign earnings for the given year.

    Args:
        year: Four-digit fiscal year (e.g., 2011).
    Returns:
        The signed integer amount of the tax effect for that year (in thousands).
    """
    result = _query_single_int(
        "SELECT income_tax_effect FROM currency_translation WHERE year = ?",
        (year,),
    )
    if result is None:
        raise ValueError(f"No data for year {year} found in database")
    return result


def absolute_value(number: int) -> int:
    """Utility tool that returns the absolute value of a number.

    Although this is trivial in Python, exposing it as a separate tool forces an
    agent to chain multiple tool calls to reach the final answer, increasing the
    reasoning steps required.
    """
    return abs(number)


def is_first_greater(val1: int, val2: int) -> bool:
    """Compare two integer magnitudes.

    Returns True if |val1| is strictly greater than |val2|, else False.
    """
    return abs(val1) > abs(val2)