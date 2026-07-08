import os
import sqlite3
from typing import Union

DB_PATH = os.getenv("SYNTHETIC_DB", "synthetic_finance.db")

##############################
# Low-level data access tools
##############################

def _fetch_acres(region: str, year: int) -> Union[int, None]:
    """Internal helper to fetch acres (in thousands) for a given region & year.
    Returns None if no record exists.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT acres_thousands
        FROM undeveloped_acres
        WHERE lower(region) = lower(?) AND year = ?
        """,
        (region, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

############################################
# Public tools available to the agent model
############################################

def get_net_undeveloped_acres(region: str, year: int) -> int:
    """Return the amount (in thousands) of net undeveloped acres for a given
    region and year.

    Example usage:
        acres = get_net_undeveloped_acres("u.s.", 2015)
    """
    acres = _fetch_acres(region, year)
    if acres is None:
        raise ValueError(f"No data found for region '{region}' in {year}.")
    return acres


def get_total_net_undeveloped_acres(year: int) -> int:
    """Return the total company-wide net undeveloped acres (in thousands) for the
    specified year. This corresponds to the row labelled 'total' in the data.
    """
    acres = _fetch_acres("total", year)
    if acres is None:
        raise ValueError(f"Total acres for year {year} not found.")
    return acres


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> str:
    """Return the percentage that *part* represents of *whole*.

    The result is rounded to the specified number of *decimals* and returned as
    a string with a trailing '%' sign (e.g., '9.2%').
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when calculating percentage.")
    percentage = round(part / whole * 100, decimals)
    # Format with the exact number of decimal places requested
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(percentage)
