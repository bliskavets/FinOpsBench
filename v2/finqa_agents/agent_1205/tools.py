import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # All tools will read from the same local SQLite file

# -------------------------------------------------------------
# Helper for internal use (not exposed as a tool to the agent)
# -------------------------------------------------------------

def _fetch_single_value(year: int, category: str) -> float:
    """Low–level DB access to fetch a single numeric value for a given year & category."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT value_millions
            FROM hedges
            WHERE year = ? AND lower(category) = lower(?)
            """,
            (year, category),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for year={year}, category='{category}'.")
        return row[0]
    finally:
        conn.close()

# -------------------------------------------------------------
# Public tools (visible to the LLM agent)
# -------------------------------------------------------------

def get_hedge_value_millions(year: int, category: str) -> float:
    """Return the numeric hedge value (in millions) for the specified year and category.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2013).
    category : str
        Hedge category name as it appears in management reports, e.g.,
        "hedges of loans and lending-related commitments" or
        "cva and hedges of cva".
    """
    return _fetch_single_value(year, category)


def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers."""
    return sum(numbers)


def percentage(part: float, whole: float, absolute: bool = True) -> float:
    """Compute the percentage that `part` represents of `whole`.

    If `absolute` is True (default), absolute values of both `part` and `whole`
    will be used, which is useful when dealing with gains/losses that may be
    negative in sign.
    """
    if absolute:
        part = abs(part)
        whole = abs(whole)
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage: denominator is zero.")
    return (part / whole) * 100