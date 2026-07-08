import sqlite3
import os
from typing import Optional

# Default path to the SQLite database that `synthetic_db_generator.py` produces.
# Can be overridden by setting the environment variable `SYNTHETIC_DB_PATH`.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetch_single_value(query: str, params: tuple, db_path: Optional[str] = None) -> int:
    """Internal helper to execute a scalar SELECT that returns a single integer."""
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("Query returned no result: {} {}".format(query, params))
    return int(row[0])


# ========================= PUBLIC TOOLS FOR THE AGENT ========================= #

def get_monthly_shares_purchased_thousands(year: int, month: str) -> int:
    """
   Return the number of shares (in thousands) repurchased in a specific month of a
    given year.

    Parameters
    ----------
    year : int
        The calendar year. Example: 2018.
    month : str
        The name of the month (case-insensitive). Example: "December".

    Returns
    -------
    int
        Total shares purchased during the specified month, expressed in thousands.
    """
    query = (
        """
        SELECT shares_purchased_thousands
        FROM repurchase_data
        WHERE LOWER(month) = LOWER(?) AND year = ?
        """
    )
    return _fetch_single_value(query, (month, year))


def get_quarter_total_shares_purchased_thousands(year: int, quarter: int) -> int:
    """
   Return the total number of shares (in thousands) repurchased in a given quarter
    of a given year.

    The function sums the monthly amounts stored in the database for the months
    belonging to the requested quarter.

    Parameters
    ----------
    year : int
        The calendar year. Example: 2018.
    quarter : int
        Quarter number (1 – 4). Example: 4 for Q4.

    Returns
    -------
    int
        Sum of shares purchased across all months of the specified quarter,
        expressed in thousands.
    """
    query = (
        """
        SELECT SUM(shares_purchased_thousands)
        FROM repurchase_data
        WHERE year = ? AND quarter = ? AND LOWER(month) != 'total'
        """
    )
    return _fetch_single_value(query, (year, quarter))
