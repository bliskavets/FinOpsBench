import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path("synthetic_finance.db")

############################
# Low-level DB interaction #
############################

def _get_connection():
    """Return a *new* SQLite connection to the synthetic finance DB.
    The connection is opened in read-only mode to ensure tools remain
    pure utility functions and cannot alter the dataset.
    """
    # URI trick to open read-only
    uri = DB_PATH.resolve().as_uri().replace("file://", "file:////") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)

#############################################
# Public tools that are exposed to the agent #
#############################################


def list_available_years_for_liability() -> List[int]:
    """Return a sorted list of years for which a deferred compensation &
    benefit *liability* amount is available.

    This helps the agent to discover which years can be queried with the
    more specific amount-fetching tool.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT year FROM deferred_comp_benefit_liability
            ORDER BY year
            """
        )
        years = [row[0] for row in cur.fetchall()]
    return years


def get_deferred_comp_benefit_liability(year: int) -> float:
    """Return the *liability* amount (in millions) for a given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2018).

    Returns
    -------
    float
        Amount expressed in millions of USD.

    Raises
    ------
    KeyError
        If the requested year is not present in the database.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT amount FROM deferred_comp_benefit_liability
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise KeyError(f"No liability data for year {year}.")
    return float(row[0])


def calculate_percentage_decrease(previous_value: float, current_value: float, decimals: int = 2) -> str:
    """Calculate the percentage *decrease* between two numeric values.

    This helper intentionally returns a formatted string to make it
    directly comparable with the expected answer format.

    Parameters
    ----------
    previous_value : float
        The earlier (baseline) value.
    current_value : float
        The later value to compare against `previous_value`.
    decimals : int, optional
        Number of decimal places to round the result to (default 2).

    Returns
    -------
    str
        Percentage decrease rounded to the desired precision, followed by
        the `%` sign (e.g. "7.97%").
    """
    if previous_value == 0:
        raise ZeroDivisionError("previous_value cannot be zero when computing percentage decrease.")
    percent = (previous_value - current_value) / previous_value * 100
    return f"{percent:.{decimals}f}%"


__all__ = [
    "list_available_years_for_liability",
    "get_deferred_comp_benefit_liability",
    "calculate_percentage_decrease",
]