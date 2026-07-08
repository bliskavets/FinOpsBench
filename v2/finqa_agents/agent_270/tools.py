import sqlite3
from functools import lru_cache
from typing import List, Tuple

# Path to the database that `synthetic_db_generator.py` produces.  
# A real agent runner will make sure the DB exists before any tool is called.
_DB_PATH = "synthetic_finance.db"

###############################################################################
#                               DB UTILITIES                                 #
###############################################################################

@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:
    """Return a cached sqlite3 connection to the synthetic database."""
    return sqlite3.connect(_DB_PATH)

###############################################################################
#                                   TOOLS                                    #
###############################################################################

def get_share_award_fair_value(year: int) -> float:
    """Return the weighted-average grant-date fair value (in dollars) of share
    awards for the specified *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2006, 2007, …).

    Returns
    -------
    float
        Fair value expressed in dollars. Raises a `ValueError` if the year is
        not present in the database.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT fair_value FROM share_award_fair_values WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No fair-value information found for year {year}.")
    return float(row[0])

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    Formula used::

        (new_value - old_value) / old_value * 100.

    Parameters
    ----------
    old_value : float
        Baseline value (denominator).
    new_value : float
        Comparison value (numerator).

    Returns
    -------
    float
        Percentage change expressed as a positive or negative number.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return (new_value - old_value) / old_value * 100.0