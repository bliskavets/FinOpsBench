import sqlite3
from decimal import Decimal, ROUND_HALF_UP

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def get_balance_end_of_year(year: int) -> float:
    """
    Retrieve the balance of gross liability for unrecognized tax benefits
    (in millions of USD) at the end of the specified year.

    Parameters
    ----------
    year : int
        Calendar year for which the balance is requested (e.g. 2015).

    Returns
    -------
    float
        The balance (in millions). If the year is not present in the database
        the function raises a ValueError.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT balance_end_year_millions FROM gross_unrecognized_tax_benefits WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year {year} not found in the database.")
    return float(row[0])


def compute_percentage_change(previous: float, current: float, precision: int = 1) -> str:
    """
    Compute the year-over-year percentage change from *previous* to *current*.

    The result is rounded half-up to the number of decimal places specified by
    `precision` and returned as a string with a trailing percent sign.

    Example
    -------
    >>> compute_percentage_change(74.6, 75.9)
    '1.9%'
    """
    if previous == 0:
        raise ZeroDivisionError("Previous value cannot be zero when computing percentage change.")
    change = (current - previous) / previous * 100.0
    rounded = Decimal(change).quantize(Decimal("1." + "0" * precision), rounding=ROUND_HALF_UP)
    return f"{rounded}%"