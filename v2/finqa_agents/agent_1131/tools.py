import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: tuple = ()):  # internal helper, not a tool
    """Execute a read-only query against the sqlite database and return the first column of the first row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned from the database for query: %s" % query)
    return row[0]


def get_fhlb_stock_investment(year: int) -> float:
    """
    Return the company's investment in FHLB stock (in millions of USD) for a given year.

    Parameters
    ----------
    year : int
        The calendar year for which the investment amount is requested (e.g. 2013).

    Returns
    -------
    float
        The investment amount expressed in millions of dollars.
    """
    return float(_query_db(
        "SELECT investment_million FROM fhlb_stock_investment WHERE year = ?;",
        (year,)
    ))


def calculate_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """
    Compute the ratio of two numeric values as numerator / denominator.

    This utility lets the agent delegate arithmetic instead of performing it mentally.

    Returns
    -------
    float
        The computed ratio (not rounded).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    return float(numerator) / float(denominator)
