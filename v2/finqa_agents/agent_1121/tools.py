import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default path where the generator stores the DB


def fetch_maturity(year: int) -> Union[int, None]:
    """Fetch the scheduled debt maturity amount (in dollars) for a given year.

    Parameters
    ----------
    year : int
        Four-digit calendar year, e.g. 2008.

    Returns
    -------
    int | None
        The maturity amount for that year if the year exists in the database, otherwise None.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT amount FROM debt_maturities WHERE year = ?;", (year,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def calc_percentage_growth(start_value: int, end_value: int) -> str:
    """Compute the percentage growth from `start_value` to `end_value` and return it as a rounded string.

    The growth rate is calculated as (end - start) / start * 100.
    The result is rounded to the nearest whole percentage point and returned with a '%' symbol appended.
    """
    if start_value == 0:
        raise ValueError("Start value cannot be zero when computing growth rate")
    growth = (end_value - start_value) / start_value * 100
    return f"{round(growth)}%"