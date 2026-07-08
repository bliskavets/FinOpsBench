import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default location of the synthetic database


def _connect():
    """Helper to get a read-only connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Primary information-retrieval tools (database abstractions)
# ---------------------------------------------------------------------------

def get_available_liability_years() -> List[int]:
    """
    Return a list of calendar years for which U.S. pharmaceutical sales return,
    rebate, and discount end-of-year liability data exist in the database.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT year FROM us_pharma_liability ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_liability_end_of_year(year: int) -> float:
    """
    Given a calendar year, return the corresponding end-of-year liability balance
    (in millions of U.S. dollars) for U.S. pharmaceutical sales returns, rebates,
    and discounts. Raises ValueError if the year does not exist in the data set.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT liability_end_of_year FROM us_pharma_liability WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No liability record found for year {year}.")
    return row[0]


# ---------------------------------------------------------------------------
# Utility tools (pure-python helpers not exposing raw SQL)
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Return the percentage change from old_value to new_value."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0


def round_to_whole_percent(value: float) -> int:
    """Round a floating-point percentage to the nearest whole percent (int)."""
    return int(round(value))
