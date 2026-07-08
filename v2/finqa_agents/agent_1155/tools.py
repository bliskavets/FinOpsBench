import sqlite3
from functools import wraps

DB_PATH = "synthetic_finance.db"


def _with_connection(func):
    """Decorator that opens/closes a connection around a DB access call."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            result = func(conn, *args, **kwargs)
        finally:
            conn.close()
        return result
    return wrapper


@_with_connection
def get_asset_retirement_obligation_as_of_jan1(conn, year):
    """
    Return the asset retirement obligation amount (in millions of USD) that
    was reported as of January 1 for the specified fiscal *year*.

    Parameters
    ----------
    year : int
        The calendar year for which the January 1 opening balance is
        requested (e.g. 2002, 2003).

    Returns
    -------
    float
        The obligation amount in millions.  If the information does not
        exist in the database an exception is raised.
    """
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM asset_retirement_obligations
        WHERE year = ? AND reference_date = 'January 1';
        """,
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No January 1 asset retirement obligation found for year {year}.")
    return float(row[0])


def calculate_average_two_values(value1, value2):
    """
    Compute and return the arithmetic mean of *value1* and *value2*.

    Both inputs are expected to be numeric (int or float).  The result is
    returned as a float.
    """
    return (value1 + value2) / 2.0
