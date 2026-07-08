import sqlite3
from typing import Optional

# Path to the SQLite database that synthetic_db_generator.py creates.
DB_PATH = "synthetic_finance.db"


def get_benefit_payment_amount(plan_name: str, year: int) -> Optional[int]:
    """Return the expected benefit payment amount (in millions) for a given plan and year.

    Parameters
    ----------
    plan_name: str
        Name of the benefit plan (e.g. "qualified defined benefit pension plans").
    year: int
        Calendar year for which the expected payment amount is requested.

    Returns
    -------
    Optional[int]
        The amount in millions of dollars if found, otherwise None.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM benefit_payments
        WHERE lower(plan) = lower(?) AND year = ?
        """,
        (plan_name, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]
