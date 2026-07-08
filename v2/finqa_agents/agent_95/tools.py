import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # SQLite file produced by synthetic_db_generator.py

############################
# Helper / internal method #
############################

def _fetch_single_value(query: str, params: tuple) -> int:
    """Internal helper that executes *query* and returns the first column of the first row.
    Raises RuntimeError if the query returns no rows.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("No data found for given parameters")
        return row[0]

################
#   TOOLS      #
################

def list_available_percentage_rent_years() -> List[int]:
    """Return a list of all fiscal years for which *percentage rent* data is available."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT year FROM percentage_rents ORDER BY year DESC")
        return [row[0] for row in cur.fetchall()]


def get_percentage_rent_amount(year: int) -> int:
    """Return the **amount in thousands of dollars** of percentage rents for the specified *year*."""
    return _fetch_single_value(
        "SELECT amount_thousands FROM percentage_rents WHERE year = ?", (year,)
    )


def add_two_amounts(amount1: int, amount2: int) -> int:
    """Utility tool – add two integer dollar amounts (both already expressed in thousands) and return the sum."""
    return amount1 + amount2
