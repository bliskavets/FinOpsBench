import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path("synthetic_finance.db")

def _get_connection():
    """Internal helper to obtain a read-only connection to the synthetic DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. Make sure synthetic_db_generator.py has been run."
        )
    # SQLite URI for read-only mode (prevents accidental writes via tools)
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)


def fetch_aoce_value(year: int) -> float:
    """
    Retrieve the Accumulated Other Comprehensive Earnings (Loss) amount, in millions
    of dollars, that Ball Corporation reported for the specified *year* (e.g. 2006).

    Parameters
    ----------
    year : int
        Calendar year for which the AOCE value is requested.

    Returns
    -------
    float
        AOCE value (in millions of USD).  Raises ValueError if the year is not
        found in the database.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT value_millions FROM aoce_history WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"AOCE value for year {year} not found in the database.")
    return float(row[0])


def list_available_aoce_years() -> List[int]:
    """Return a sorted list of all years that have AOCE data in the database."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT year FROM aoce_history ORDER BY year ASC;")
        years = [int(r[0]) for r in cur.fetchall()]
    return years


def calculate_percentage_change(old_value: float, new_value: float) -> int:
    """
    Calculate the percentage change from *old_value* to *new_value* and round it
    to the nearest whole number.

    A positive result means AOCE increased; a negative result means it decreased.

    Parameters
    ----------
    old_value : float
        Baseline AOCE figure.
    new_value : float
        Subsequent AOCE figure to compare against *old_value*.

    Returns
    -------
    int
        Rounded percentage change.  For example, 462 means a +462 % change.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change because the old value is 0.")
    pct = (new_value - old_value) / abs(old_value) * 100.0
    return round(pct)