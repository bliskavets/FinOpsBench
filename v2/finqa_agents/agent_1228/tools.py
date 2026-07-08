import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached SQLite connection to the synthetic database."""
    return sqlite3.connect(DB_PATH)


def fetch_incentive_share_balance(year: int) -> int:
    """
    Retrieve the year-end balance (in shares, thousands) of non-vested
    incentive/performance unit shares for the specified year.

    Parameters
    ----------
    year : int
        Calendar year whose December-31 balance is requested. Example: 2013.

    Returns
    -------
    int
        Balance expressed in shares (thousands). If the year does not exist in
        the database, the function raises a ValueError so that an agent learns
        the request was invalid.
    """
    conn = _get_connection()
    cur = conn.execute(
        "SELECT shares_in_thousands FROM nonvested_incentive_shares WHERE year=?",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No balance data found for year {year}.")
    return row[0]


def compute_balance_difference(start_year: int, end_year: int) -> int:
    """
    Calculate the net change in the non-vested incentive/performance unit share
    balance between two years.

    The value is computed as: balance_end_year – balance_start_year.
    Both balances are independently fetched via `fetch_incentive_share_balance`.

    Returns
    -------
    int
        The difference in shares (thousands). Positive values indicate growth.
    """
    start_bal = fetch_incentive_share_balance(start_year)
    end_bal = fetch_incentive_share_balance(end_year)
    return end_bal - start_bal