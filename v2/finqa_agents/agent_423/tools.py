import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection():
    """Helper that returns a sqlite3 connection to the synthetic DB.
    A small wrapper to keep connection logic in one place.
    """
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
#   Tools exposed to the agent
# ---------------------------------------------------------------------------

def list_years_with_intrinsic_values() -> List[int]:
    """
    Return a sorted list of fiscal years for which an intrinsic value of stock
    options is available in the database.
    This allows an agent to discover the valid years before requesting a
    specific year's value.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM stock_option_intrinsic_value ORDER BY year ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_intrinsic_value(year: int) -> float:
    """
    Retrieve the intrinsic value of stock options (in USD millions) for the
    specified fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2009).

    Returns
    -------
    float
        The intrinsic value (in millions of USD) of stock options exercised
        during the given year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT intrinsic_value_million FROM stock_option_intrinsic_value WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No intrinsic value recorded for year {year}.")
    return float(row[0])


def calculate_percentage_change(new_number: float, old_number: float) -> float:
    """
    Compute the percentage change from `old_number` to `new_number`.

    The formula applied is:
        ((new - old) / old) * 100

    The result is rounded to one decimal place, mirroring typical financial
    statement presentation.

    Parameters
    ----------
    new_number : float
        The later or comparative-period value.
    old_number : float
        The base-period value.

    Returns
    -------
    float
        Percentage change rounded to one decimal place.
    """
    if old_number == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base value of zero.")
    percent = (new_number - old_number) / old_number * 100.0
    return round(percent, 1)