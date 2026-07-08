import sqlite3
from typing import Tuple

DB_PATH = "synthetic_finance.db"

# ------------------------------
# Database-based information tools
# ------------------------------

def get_utility_other_income(year: int) -> float:
    """
    Retrieve the amount of "other income" (in millions of dollars) reported by the
    utility segment for a particular year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g. 2005, 2006).

    Returns
    -------
    float
        The corresponding other-income value expressed in millions of dollars.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT other_income_million
        FROM utility_other_income
        WHERE year = ?;
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No other-income data found for year {year}.")

    return float(row[0])


# ------------------------------
# Pure-python utility tools
# ------------------------------

def calculate_percentage_increase(old_value: float, new_value: float) -> float:
    """
    Compute the percentage increase from an old value to a new value.

    The formula used is (new − old) / old × 100.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing percentage increase.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """
    Format a numeric percentage to a human-readable string with a percent sign.

    By default, one decimal place is kept (e.g. 40.5%).
    """
    return f"{round(value, decimals)}%"