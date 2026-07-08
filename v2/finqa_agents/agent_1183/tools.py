import sqlite3
from pathlib import Path
from typing import Union

DB_PATH = Path("synthetic_finance.db")


def _get_connection():
    """Return a new sqlite connection to the synthetic finance db."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"The database {DB_PATH} was not found. Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Tool 1 – data access layer
# ---------------------------------------------------------------------------

def fetch_net_revenue(year: int) -> int:
    """Return the net revenue (in millions of USD) for a given year.

    The value is pulled from the synthetic finance database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT net_revenue_millions FROM revenues WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net revenue information available for the year {year}.")
        return row[0]


# ---------------------------------------------------------------------------
# Tool 2 – numerical helper
# ---------------------------------------------------------------------------

def calculate_percent_change(old_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Return the percentage change from old_value to new_value.

    The result is a float representing the percent difference, rounded to
    one decimal place (e.g. 3.8 for a 3.8% increase).
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percent change when the old value is zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, 1)
