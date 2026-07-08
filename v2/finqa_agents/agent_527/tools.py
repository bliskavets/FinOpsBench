import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"  # default location created by the generator

# -----------------------------------------------------------------------------
# Tool 1
# -----------------------------------------------------------------------------

def fetch_client_deposits_year(year: int) -> int:
    """Return the amount (in millions of USD) of client deposits for the given year.

    Example::
        >>> fetch_client_deposits_year(2018)
        180149
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_million
          FROM deposit_balances
         WHERE year = ?
           AND deposit_type = 'client deposits';
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No client-deposit record for year {year}")
    return row[0]

# -----------------------------------------------------------------------------
# Tool 2
# -----------------------------------------------------------------------------

def percentage_change(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Compute the percentage change from *old_value* to *new_value* rounded to one decimal.

    Returns the numeric percentage (e.g., 2.0 for a 2.0% increase).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change")
    change = (new_value - old_value) / old_value * 100
    return round(change, 1)
