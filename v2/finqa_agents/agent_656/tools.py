import sqlite3
from functools import lru_cache
from typing import Union

# Path to the synthetic database generated in the previous step.
DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Internal helper (not meant to be used directly by the agent).
# -----------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached sqlite3 connection to the finance database."""
    # `check_same_thread=False` allows sqlite to be accessed from different
    # threads should the agent run tools concurrently.
    return sqlite3.connect(DB_PATH, check_same_thread=False)

# -----------------------------------------------------------------------------
# Public tools available to an agent
# -----------------------------------------------------------------------------

def fetch_opening_balance(year: Union[int, str]) -> float:
    """Retrieve the opening (beginning-of-year) warranty-reserve balance for the specified fiscal year.

    Args:
        year (int | str): Fiscal year of interest (e.g. 2006).

    Returns:
        float: Opening balance expressed in thousands of dollars.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT opening_balance FROM warranty_reserve_balances WHERE year = ?;""",
        (int(year),),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No opening balance found for year {year}.")
    return float(row[0])


def fetch_closing_balance(year: Union[int, str]) -> float:
    """Retrieve the closing (end-of-year) warranty-reserve balance for the specified fiscal year.

    Args:
        year (int | str): Fiscal year of interest (e.g. 2006).

    Returns:
        float: Closing balance expressed in thousands of dollars.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT closing_balance FROM warranty_reserve_balances WHERE year = ?;""",
        (int(year),),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No closing balance found for year {year}.")
    return float(row[0])


def calculate_percentage_change(begin_balance: float, end_balance: float) -> str:
    """Calculate the percentage change from `begin_balance` to `end_balance`.

    The result is rounded to one decimal place and returned as a string with a
    trailing percent sign (e.g. "32.6%").

    Args:
        begin_balance (float): Opening balance.
        end_balance (float): Closing balance.

    Returns:
        str: Percentage change formatted with one decimal place and a '%' sign.
    """
    if begin_balance == 0:
        raise ValueError("Beginning balance is zero; cannot compute percent change.")
    pct = round((end_balance - begin_balance) / begin_balance * 100, 1)
    return f"{pct}%"