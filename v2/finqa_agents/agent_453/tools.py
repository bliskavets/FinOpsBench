import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_one(query: str, params: tuple):
    """Internal helper to run a SELECT returning a single row/column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def get_available_dividend_years() -> List[int]:
    """
    Return a sorted list with all fiscal years for which dividend information
    is stored in the database.  Example output: [2009, 2010, 2011]
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM dividends ORDER BY year ASC;")
    years = [r[0] for r in cur.fetchall()]
    conn.close()
    return years


def get_dividend_amount(year: int) -> float:
    """
    Fetch the cash dividend (in million USD) received for the specified year.

    Args:
        year: Four-digit fiscal year (e.g., 2011).
    Returns:
        Dividend amount as a float.  Raises ValueError if the year is unknown.
    """
    row = _fetch_one(
        "SELECT amount_million FROM dividends WHERE year = ?;", (year,)
    )
    if row is None:
        raise ValueError(f"No dividend information for year {year}")
    return float(row[0])


def calculate_percentage_growth(old_value: float, new_value: float) -> float:
    """
    Utility tool that returns percentage growth from old_value to new_value,
    rounded to one decimal place.  Example: (71, 78) -> 9.9
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing growth")
    growth = (new_value - old_value) / old_value * 100.0
    return round(growth, 1)
