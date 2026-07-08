import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def fetch_debt_maturity(year: int) -> int:
    """
    Return the scheduled long-term debt maturity (in thousands of U.S. dollars)
    for the specified calendar year.

    Parameters
    ----------
    year : int
        The calendar year for which the user wants to know the maturity amount.

    Returns
    -------
    int
        Debt maturing in the given year, expressed in thousands of dollars.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM debt_maturities WHERE year = ?", (year,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No maturity data found for year {year}.")
    return row[0]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def calculate_relative_percentage(value: Union[int, float], reference: Union[int, float]) -> str:
    """
    Given two numeric quantities, compute what percentage *value* represents
    relative to *reference* and return it as a string with a percent sign.

    The result is rounded to the nearest whole percent following standard
    mathematical rounding rules.

    Example
    -------
    >>> calculate_relative_percentage(687_376, 600_883)
    '114%'
    """
    if reference == 0:
        raise ZeroDivisionError("Reference value cannot be zero when computing a percentage.")

    percent = round((value / reference) * 100)
    return f"{percent}%"