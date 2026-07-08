import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


@lru_cache(maxsize=None)
def _get_connection():
    """Internal helper that returns a cached connection to the SQLite DB."""
    return sqlite3.connect(DB_PATH)


def get_basic_weighted_shares(year: int) -> float:
    """
    Return the weighted-average common shares outstanding for *basic* computations
    (in millions) for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2016).

    Returns
    -------
    float
        The number of weighted-average common shares outstanding for basic
        EPS computations, expressed in millions of shares.
    """
    con = _get_connection()
    cur = con.cursor()
    cur.execute(
        """
        SELECT value
        FROM shares_statistics
        WHERE year = ? AND metric = 'basic';
        """,
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No basic shares data found for year {year}.")
    return float(row[0])


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute the percentage change from *old_value* to *new_value*.

    The calculation is (new - old) / old * 100.

    Parameters
    ----------
    new_value : float
        The more recent value.
    old_value : float
        The earlier value to compare against.

    Returns
    -------
    float
        Percentage change expressed as a signed float (e.g., -3.5 means a
        3.5% decrease).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """
    Format a numeric percentage (e.g., -3.456) into a string with a percent
    sign and a fixed number of decimal places (default 1).

    Parameters
    ----------
    value : float
        The numeric percentage to format.
    decimals : int, optional
        Number of decimal places in the output string.

    Returns
    -------
    str
        Formatted percentage string such as "-3.5%" or "4.0%".
    """
    rounded = round(value, decimals)
    return f"{rounded:.{decimals}f}%"