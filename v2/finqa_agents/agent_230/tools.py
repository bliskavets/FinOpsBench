import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"  # Default location of the sqlite database

############################
# Tools for the agent      #
############################

def get_available_fiscal_years(db_path: str = DB_PATH) -> List[int]:
    """Return a list of fiscal years for which cumulative foreign currency translation data exists."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year FROM cumulative_foreign_currency_translation ORDER BY year DESC;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_cumulative_translation_amount(year: int, db_path: str = DB_PATH) -> Optional[int]:
    """Return the cumulative foreign currency translation amount (in millions) for a given fiscal year.

    If the year is not found, the function returns None.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_millions FROM cumulative_foreign_currency_translation WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_all_cumulative_translation_data(db_path: str = DB_PATH) -> Dict[int, int]:
    """Return a mapping {year: amount_millions} for all available years."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT year, amount_millions FROM cumulative_foreign_currency_translation;")
    data = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return data
