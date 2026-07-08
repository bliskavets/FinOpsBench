import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default path where synthetic_db_generator.py stores the database


def _connect():
    """Internal helper to open a read-only connection to the SQLite database."""
    # uri=True so we can open the file in read-only mode. If the file does not exist the
    # agent will immediately fail which is desirable during evaluation.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# -------------------------- Public tool functions -------------------------- #

def get_option_fair_value(year: int) -> float:
    """Return the weighted-average fair value (in dollars) of options granted for the given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2009).

    Returns
    -------
    float
        Fair value for that year. Raises a KeyError if the year is not present.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT fair_value FROM option_fair_values WHERE year = ?", (year,))
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"No fair value stored for year {year}.")
        return float(row[0])
    finally:
        conn.close()


def list_years_with_fair_values() -> List[int]:
    """Return a sorted list of all years for which a fair value is stored in the database."""
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM option_fair_values ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def calculate_growth_rate(current_value: float, previous_value: float) -> float:
    """Compute the percentage growth rate from previous_value to current_value.

    The result is rounded to one decimal place (e.g., -44.9).
    """
    if previous_value == 0:
        raise ZeroDivisionError("Previous value is zero; growth rate undefined.")
    rate = (current_value - previous_value) / previous_value * 100
    return round(rate, 1)
