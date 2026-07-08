import sqlite3
from functools import wraps
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default path created by synthetic_db_generator.py


def with_connection(func):
    """Decorator that opens/closes a sqlite connection around the wrapped call."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            result = func(conn, *args, **kwargs)
        finally:
            conn.close()
        return result

    return wrapper


@with_connection
def get_risk_free_rate(conn: sqlite3.Connection, year: int) -> float:
    """
    Retrieve the risk-free interest rate (expressed in percent) for a specific year.

    Arguments
    ---------
    year : int
        Calendar year for which the rate is requested (e.g., 2004).

    Returns
    -------
    float
        The risk-free interest rate for the given year, for example 4.60.
    """
    cur = conn.cursor()
    cur.execute(
        "SELECT rate FROM interest_rates WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Risk-free interest rate for year {year} not found in database.")
    return float(row[0])


def compute_percent_increase(start_rate: Union[int, float], end_rate: Union[int, float]) -> float:
    """
    Compute the percentage increase from start_rate to end_rate.

    The formula used is: ((end_rate − start_rate) / start_rate) × 100.

    Arguments
    ---------
    start_rate : float
        The initial value.
    end_rate   : float
        The final value.

    Returns
    -------
    float
        Percentage change, positive if end_rate > start_rate.
    """
    if start_rate == 0:
        raise ZeroDivisionError("start_rate cannot be zero when computing percent increase.")
    return (end_rate - start_rate) / start_rate * 100.0