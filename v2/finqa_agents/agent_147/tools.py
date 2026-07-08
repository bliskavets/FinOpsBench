import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Union[float, None]:
    """Internal helper to execute a scalar select and return the value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_rent_obligations_for_period(period: str) -> float:
    """
   Return the total lease rent obligations (in millions) for a given period.

    Example use-case:  >>> get_rent_obligations_for_period("2008")  # → 323.9
    """
    query = "SELECT rent_obligations FROM lease_commitments WHERE period = ?"
    value = _fetch_single_value(query, (period,))
    if value is None:
        raise ValueError(f"Period '{period}' not found in lease_commitments table.")
    return float(value)


def get_sublease_rental_income_for_period(period: str) -> float:
    """
   Return the *absolute* amount of sub-lease rental income (in millions) that offsets
    the lease rent obligations for the specified period.

    Example:  >>> get_sublease_rental_income_for_period("2008")  # → 40.9
    """
    query = "SELECT sublease_rental_income FROM lease_commitments WHERE period = ?"
    value = _fetch_single_value(query, (period,))
    if value is None:
        raise ValueError(f"Period '{period}' not found in lease_commitments table.")
    return float(value)


def calc_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """
   Compute `part / whole` expressed as a percentage rounded to *decimals* decimal
    places, returned as a string with a trailing "%" sign.

    Example: >>> calc_percentage(40.9, 323.9)  # → '12.6%'
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' argument cannot be zero when computing percentage.")
    pct = round((part / whole) * 100, decimals)
    fmt = f"{pct:.{decimals}f}%" if decimals > 0 else f"{int(pct)}%"
    return fmt
