import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default name used by the generator


def _get_connection():
    """Internal helper – opens a read-only connection to the synthetic DB."""
    # `mode=ro` makes the URI read-only so tools cannot change the data.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# -------------------------  PUBLIC TOOLS  -------------------------

def fetch_pension_expense_including_special_items(year: int) -> float:
    """
    Return the company’s pension expense *including special items* for the
    specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which the pension expense should be retrieved (e.g. 2018).

    Returns
    -------
    float
        The pension expense (in the same currency units as reported).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT expense_including_special_items
              FROM pension_expenses
             WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No pension expense data available for year {year}.")
        return float(row[0])


def calculate_decrease(previous_year_amount: float, later_year_amount: float) -> float:
    """
    Calculate the decrease between two monetary amounts that correspond to a
    prior year and a later year.

    The function simply returns: previous_year_amount - later_year_amount and
    rounds the result to one decimal point to match typical financial
    reporting precision.

    Example
    -------
    >>> calculate_decrease(91.8, 27.6)
    64.2
    """
    return round(previous_year_amount - later_year_amount, 1)


__all__ = [
    "fetch_pension_expense_including_special_items",
    "calculate_decrease",
]