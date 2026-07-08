import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # the DB generator writes here by default


def _query_single_value(sql: str, params: tuple = ()) -> Union[float, int, None]:
    """Internal helper to run a query that is expected to return a single value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_mst_operating_profit_years() -> List[int]:
    """
    Return a list with all years for which an operating-profit figure is stored
    for the MST business segment. Years are returned as integers sorted in
    ascending order (e.g., [2011, 2012, 2013]).
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM mst_financials ORDER BY year ASC;")
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_mst_operating_profit(year: int) -> float:
    """
    Given a fiscal year (e.g., 2012), return MST's operating profit in millions
    for that year as a float. If the year is not present, the function returns
    None.
    """
    value = _query_single_value(
        "SELECT operating_profit_mil FROM mst_financials WHERE year = ?;", (year,)
    )
    return value


def compute_arithmetic_mean(numbers: List[float]) -> float:
    """
    Compute the arithmetic mean of a list of numeric values. The list must not
    be empty. The mean is returned as a float.
    """
    if not numbers:
        raise ValueError("Cannot compute mean of an empty list")
    return sum(numbers) / len(numbers)


def round_to_nearest_int(value: float) -> int:
    """
    Round *value* to the nearest integer using standard rounding rules and
    return the resulting int.
    """
    return int(round(value))