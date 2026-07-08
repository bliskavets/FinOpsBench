import sqlite3
import os
import math

# The database path can be overridden by setting the environment variable
# `SYNTHETIC_DB_PATH`.  Otherwise, we fall back to the default name that
# the generators use.
DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")

######################################################################
# Tool 1
######################################################################

def get_interest_expense(year: int) -> int:
    """
    Retrieve Schlumberger's interest expense for the given year.

    Parameters
    ----------
    year : int
        The fiscal year for which the interest expense is requested (e.g., 2010).

    Returns
    -------
    int
        The interest expense expressed in millions of USD for the requested year.

    Usage example
    -------------
    >>> get_interest_expense(2010)
    207
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database not found at '{DB_PATH}'. Make sure the synthetic database has been generated."
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_million FROM interest_expense WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No interest expense data found for year {year}.")

    return row[0]

######################################################################
# Tool 2
######################################################################

def calculate_percentage_growth(start_amount: int, end_amount: int) -> str:
    """
    Calculate the percentage growth from `start_amount` to `end_amount`.

    The formula used is:
        growth_rate = (end_amount - start_amount) / start_amount

    The returned string is the growth rate expressed as a percentage rounded
    to the nearest whole percent with a percent sign (e.g., "44%").

    Parameters
    ----------
    start_amount : int
        The starting numeric value (e.g., 207).
    end_amount : int
        The ending numeric value (e.g., 298).

    Returns
    -------
    str
        The growth rate as a human-readable percentage string (e.g., "44%").
    """
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero when computing growth rate.")

    growth_rate = (end_amount - start_amount) / start_amount
    percentage = int(round(growth_rate * 100))  # nearest whole number
    return f"{percentage}%"