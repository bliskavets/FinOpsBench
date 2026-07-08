import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Internal helper to fetch a single scalar value from the database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in database")
        return row[0]
    finally:
        conn.close()


def get_operating_cash_flow_millions(year: int) -> int:
    """
    Return net cash provided by operating activities for the given fiscal year.
    The figure is expressed in millions of USD.
    Example: get_operating_cash_flow_millions(2013) -> 20776
    """
    return int(_fetch_single_value(
        "SELECT operating_cash_million FROM cash_flow WHERE year = ?;",
        (year,),
    ))


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Calculate the percentage change from old_value to new_value.
    Result is a positive number for an increase and negative for a decrease.
    Example: calculate_percentage_change(120, 100) -> 20.0
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percentage change")
    return (new_value - old_value) / old_value * 100.0


def format_percentage_rounded(value: float) -> str:
    """
    Convert a numeric percentage to a rounded whole-number string with a percent sign.
    Example: 9.7 -> "10%".
    """
    return f"{round(value)}%"