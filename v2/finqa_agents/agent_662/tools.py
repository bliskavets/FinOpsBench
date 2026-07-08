import os
import sqlite3
from typing import Optional

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to open a read-only SQLite connection to the finance DB."""
    path = db_path or _DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Database file '{path}' not found. Make sure synthetic_db_generator.py has been executed."
        )
    # sqlite3 in Python does not support explicit read-only flag on all platforms;
    # we open normally because tests are local and the DB is small.
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
#                       TOOLS EXPOSED TO THE AGENT
# ---------------------------------------------------------------------------

def get_gaap_capital_expenditures(year: int) -> float:
    """Return the capital expenditures on a GAAP basis for the specified fiscal year.

    Parameters
    ----------
    year: int
        The fiscal year (e.g., 2015, 2016).

    Returns
    -------
    float
        The amount (in millions of USD) of capital expenditures on a GAAP basis
        for the given year, as stored in the synthetic finance database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM   capital_expenditures
            WHERE  year = ? AND basis_type = 'GAAP'
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No GAAP capital expenditure found for year {year}.")
        return float(row[0])


def calculate_percentage_decrease(previous_value: float, current_value: float) -> float:
    """Calculate percentage decrease from previous_value to current_value.

    The result is positive when current_value < previous_value.

    Returns
    -------
    float
        The percentage decrease rounded to two decimal places (but *not* formatted).
    """
    if previous_value == 0:
        raise ValueError("Previous value cannot be zero when computing percentage decrease.")
    decrease = ((previous_value - current_value) / previous_value) * 100.0
    return round(decrease, 2)