import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _fetch_amount(year_label: str) -> Optional[int]:
    """Internal helper that queries the rental_payments table for a single label."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM rental_payments WHERE year_label = ?", (year_label,)
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def lookup_rental_payment(label: str) -> int:
    """
    Return the future minimum rental payment (in thousands of USD) corresponding to the
    provided time label.

    Parameters
    ----------
    label : str
        One of the year strings (e.g., "2011", "2012", etc.) or the special labels
        "thereafter" or "total".

    Returns
    -------
    int
        Dollar amount (in thousands) associated with the label.
    """
    amount = _fetch_amount(label)
    if amount is None:
        raise ValueError(f"No payment information found for label '{label}'.")
    return amount


def get_total_future_rental_payments() -> int:
    """
    Return the total of all future minimum rental payments (in thousands of USD).

    This is a convenience wrapper around `lookup_rental_payment('total')` so that an
    agent does not need to remember the special label.
    """
    return lookup_rental_payment("total")