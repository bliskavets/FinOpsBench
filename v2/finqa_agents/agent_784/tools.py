import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def list_available_financial_years() -> List[int]:
    """Return a list of all fiscal years for which interest-income data is stored.

    The order of the years returned is ascending (oldest first).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM interest_income ORDER BY year ASC")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_interest_income_millions(year: int) -> int:
    """Return the interest income for the given fiscal year in millions of USD."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT amount_million FROM interest_income WHERE year = ?", (year,))
    result = cur.fetchone()
    conn.close()
    if result is None:
        raise ValueError(f"No interest-income data found for year {year}.")
    return result[0]
