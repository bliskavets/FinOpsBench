import sqlite3
from typing import List, Optional

# Path to the SQLite database created by `synthetic_db_generator.py`.
DB_PATH = "synthetic_finance.db"

############################
# Low-level DB interaction #
############################

def _fetch_payment_amount(label: str) -> Optional[float]:
    """Internal helper that returns the amount for a given year label.

    Parameters
    ----------
    label : str
        The *exact* bucket label stored in the table (case-insensitive).

    Returns
    -------
    Optional[float]
        The dollar amount if the bucket exists, otherwise ``None``.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM capital_lease_future_payments
            WHERE LOWER(year) = LOWER(?)
            """,
            (label,),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

########################
# Public-facing tools  #
########################

def get_future_payment_amount(year_bucket: str) -> float:
    """Retrieve the future minimum lease payment amount for a single bucket.

    Example
    -------
    >>> get_future_payment_amount("2019")
    50331.0
    """
    amount = _fetch_payment_amount(year_bucket)
    if amount is None:
        raise ValueError(f"No payment information found for bucket: {year_bucket}")
    return amount


def get_total_future_minimum_lease_payments() -> float:
    """Return the total *undiscounted* minimum lease payments across all years."""
    amount = _fetch_payment_amount("total minimum lease payments")
    if amount is None:
        raise RuntimeError("Total minimum lease payments figure not found in database")
    return amount


def list_future_payment_buckets() -> List[str]:
    """List all year / period buckets available in the database.

    This can be used by an agent to discover which specific buckets exist before
    requesting their respective dollar amounts.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM capital_lease_future_payments")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


def explain_capital_lease_payments_concept() -> str:
    """Provide background information on what future minimum lease payments are.

    This is *not* required to solve the numerical portion of the task, but is
    included to emulate the presence of informational but non-essential tools.
    """
    return (
        "Future minimum lease payments under a capital lease represent the \n"
        "scheduled, non-cancellable payments that a lessee is obligated to make\n"
        "over the remaining term of the lease. These figures are typically \n"
        "disclosed on a year-by-year basis, along with a total across all years.\n"
    )