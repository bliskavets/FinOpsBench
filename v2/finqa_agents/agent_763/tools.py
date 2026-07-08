import sqlite3
from functools import lru_cache
from typing import Union

_DB_PATH = "synthetic_finance.db"  # default location – test harness can replace the file.

###############################################################################
# Internal helpers (not exposed as tools – agent cannot see these docstrings) #
###############################################################################

@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached SQLite connection to the synthetic database."""
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Public tools (these are the ONLY callables the agent will be allowed to use) #
###############################################################################

def get_foreign_cash_holding_on(date_iso: str) -> float:
    """
    Return the cash, cash-equivalents and short-term investments (in billions of
    USD) that were held by the company's foreign subsidiaries on the specified
    date.

    Parameters
    ----------
    date_iso : str
        A date in the format YYYY-MM-DD.  Only a handful of dates exist in the
        database; if the date is not found a ValueError is raised.
    """
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT amount_billion FROM foreign_cash_holdings WHERE date = ?", (date_iso,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data available for date {date_iso}.")
    return float(row[0])

def absolute_difference(value_a: Union[int, float], value_b: Union[int, float]) -> float:
    """
    Compute the absolute numerical difference between two numeric values and
    round the result to a single decimal place.

    This utility is intentionally generic – it can be reused for a variety of
    numeric comparisons beyond the current task.
    """
    return round(abs(float(value_a) - float(value_b)), 1)
