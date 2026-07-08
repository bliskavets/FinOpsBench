import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # the test harness will create / mount the DB using this name

###############################################################################
# Utility helpers (not exposed as tools – internal use only)                 #
###############################################################################

def _fetch_one(query: str, params: tuple) -> Union[int, str, None]:
    """Internal helper that opens a short-lived connection, executes a query
    expecting a single cell result and returns the first column of the first
    row (or None if no row exists)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None

###############################################################################
# Exposed tool functions                                                     #
###############################################################################

def get_payment_amount_for_year(lessee: str, unit: str, payment_year: str) -> int:
    """Return the scheduled future minimum lease payment (in thousands of USD)
    for the specified lessee / generating unit and payment_year.

    Example usage:  get_payment_amount_for_year("Entergy Louisiana",
                                                 "Waterford 3", "2004")
    """
    query = (
        "SELECT amount_thousands FROM lease_payments "
        "WHERE lessee = ? AND unit = ? AND payment_year = ?"
    )
    result = _fetch_one(query, (lessee, unit, payment_year))
    if result is None:
        raise ValueError("No payment schedule found for the provided arguments.")
    return int(result)


def get_total_future_minimum_payments(lessee: str, unit: str) -> int:
    """Return the total of the future minimum lease payments (in thousands of USD)
    for the given lessee / generating unit.  Internally it queries the row where
    payment_year equals the literal string 'total'."""
    query = (
        "SELECT amount_thousands FROM lease_payments "
        "WHERE lessee = ? AND unit = ? AND payment_year = 'total'"
    )
    result = _fetch_one(query, (lessee, unit))
    if result is None:
        raise ValueError("Total future minimum payment not found for the provided lessee/unit.")
    return int(result)


__all__ = [
    "get_payment_amount_for_year",
    "get_total_future_minimum_payments",
]