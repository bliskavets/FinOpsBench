import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path where the DB generator stores the file


def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run a read-only query on the synthetic database."""
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    con.close()
    return rows


def get_net_revenue_for_year(fiscal_year: int) -> float:
    """
    Return the net revenue (in USD millions) for the given fiscal year.

    Parameters
    ----------
    fiscal_year : int
        Target fiscal year (e.g., 2012, 2013).

    Returns
    -------
    float
        Net revenue amount expressed in millions of dollars.
    """
    rows = _query_db(
        "SELECT amount_million FROM net_revenue WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    if not rows:
        raise ValueError(f"No net revenue record found for fiscal year {fiscal_year}.")
    return rows[0][0]


def calculate_percentage_change(previous: float, current: float) -> float:
    """
    Calculate the percentage change from a previous numerical value to a current value.

    A negative result indicates a decline, positive indicates growth.

    Parameters
    ----------
    previous : float
        The earlier value in the series (denominator).
    current : float
        The later value in the series (numerator).

    Returns
    -------
    float
        Percentage change rounded to one decimal place (e.g., -2.8 for -2.8%).
    """
    if previous == 0:
        raise ZeroDivisionError("Previous value cannot be zero when computing percentage change.")
    change = (current - previous) / previous * 100
    # Keep a single decimal to match reporting convention
    return round(change, 1)