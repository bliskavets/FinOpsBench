import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


def _fetch_single(query: str, params: Tuple) -> float:
    """Internal helper to fetch a single float result from the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for given parameters")
    return float(row[0])


def get_eps_value(year: int, eps_type: str) -> float:
    """
    Retrieve the per-diluted-share earnings value for a given year and type.

    Parameters
    ----------
    year : int
        The fiscal year (e.g. 2010).
    eps_type : str
        Either "adjusted" or "as_reported".

    Returns
    -------
    float
        The earnings per share value in dollars.
    """
    query = """SELECT value FROM earnings_per_share WHERE year = ? AND type = ?"""
    return _fetch_single(query, (year, eps_type))


def calculate_percentage_change(previous: float, current: float) -> float:
    """
    Calculate the percentage change from a previous value to a current value.

    Formula: ((current - previous) / previous) * 100

    Parameters
    ----------
    previous : float
        The earlier value (denominator).
    current : float
        The later value (numerator after subtraction).

    Returns
    -------
    float
        The percentage change expressed as a positive or negative number.
    """
    if previous == 0:
        raise ZeroDivisionError("Previous value is zero; cannot compute percentage change.")
    return (current - previous) / previous * 100


__all__: List[str] = [
    "get_eps_value",
    "calculate_percentage_change",
]