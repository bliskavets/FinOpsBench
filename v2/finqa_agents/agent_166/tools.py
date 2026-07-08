import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # Default location used when generating the DB

# -----------------------------------------------------------------------------
# Helper-level (human facing) abstractions the agent can call
# -----------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of the years for which the database contains a year-end
    balance of redeemable non-controlling interests.
    This is a convenience discovery tool – it does not reveal the balances
    themselves, only the timeline that is available to query.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM redeemable_noncontrolling_balances")
    years = sorted(row[0] for row in cur.fetchall())
    conn.close()
    return years


def get_year_end_balance(year: int) -> int:
    """Return the $-amount (whole dollars) of redeemable non-controlling interests
    outstanding at 31 December of the specified year.
    If the year is not present in the database, a ValueError is raised.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT balance_usd FROM redeemable_noncontrolling_balances WHERE year = ?",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year {year} not found in database")
    return int(row[0])


def calculate_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute the percentage change from old_value to new_value.

    The formula applied is:  (new − old) / old * 100.
    A ZeroDivisionError is raised if old_value equals zero.
    The returned number is a raw float; the caller can format it as desired.
    """
    old_value = float(old_value)
    new_value = float(new_value)
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero – cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0