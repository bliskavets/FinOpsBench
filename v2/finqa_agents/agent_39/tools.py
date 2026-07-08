import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_one_val(query: str, params=()):
    """Internal helper to execute a query that is expected to return a single row/single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no results for params: %s" % (params,))
    return row[0]


# -----------------------------------------------------------------------------
# TOOL 1
# -----------------------------------------------------------------------------

def get_goodwill_balance(year: int) -> int:
    """Return the goodwill balance at end of the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2015, 2016).

    Returns
    -------
    int
        Balance at end of year, expressed in whole dollars.
    """
    query = "SELECT balance_at_end FROM goodwill_balances WHERE year = ?;"
    return int(_fetch_one_val(query, (year,)))


# -----------------------------------------------------------------------------
# TOOL 2
# -----------------------------------------------------------------------------

def calc_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Calculate the percentage change from `old_value` to `new_value`.

    The formula used is: ((new - old) / old) * 100.

    Parameters
    ----------
    old_value : int | float
        Original value (baseline).
    new_value : int | float
        New value after change.

    Returns
    -------
    float
        Percentage change, positive for increase, negative for decrease.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0
