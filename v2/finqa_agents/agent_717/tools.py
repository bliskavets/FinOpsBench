import sqlite3
from datetime import datetime
from typing import Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _run_query(query: str, params: Tuple = ()):
    """Internal helper to run a read-only query against the finance DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    result = cur.fetchone()
    conn.close()
    return result


# ---------------------- public tools ---------------------- #

def get_unrecognized_tax_benefit_balance(as_of_date: str) -> int:
    """
    Retrieve the recorded balance of unrecognized tax benefits at a specific date.

    Arguments
    ---------
    as_of_date : str
        A date string in the format YYYY-MM-DD (e.g. "2011-06-30").

    Returns
    -------
    int
        The balance in whole dollars. If no balance is found for the exact date,
        the function raises a ValueError.
    """
    row = _run_query(
        """
        SELECT balance
        FROM unrecognized_tax_benefits
        WHERE as_of = ?
        """,
        (as_of_date,),
    )
    if row is None:
        raise ValueError(f"No recorded balance for date {as_of_date}")
    return int(row[0])


def get_projected_reduction_range() -> Tuple[int, int]:
    """
    Obtain the projected reduction range (low, high) for unrecognized tax benefits
    stemming from IRS examinations and statute expirations.

    Returns
    -------
    Tuple[int, int]
        (low_reduction, high_reduction) in whole dollars.
    """
    row = _run_query(
        """
        SELECT low_reduction, high_reduction
        FROM projected_changes
        WHERE description LIKE '%IRS examination%'
        ORDER BY id DESC
        LIMIT 1
        """
    )
    if row is None:
        raise ValueError("Projected reduction range not found in database")
    low, high = map(int, row)
    return low, high
