import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

############################
# Helper (internal) method #
############################

def _fetch_one(query: str, params: tuple = ()) -> Optional[tuple]:
    """Internal helper to execute a SELECT that is expected to return one row.
    Returns the first row as a tuple or None if nothing is found.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

############
#   Tools  #
############

def identify_latest_year() -> int:
    """Return the most recent fiscal year for which data about cash held by foreign subsidiaries is available."""
    result = _fetch_one("SELECT MAX(fiscal_year) FROM foreign_cash;")
    if result is None or result[0] is None:
        raise ValueError("No data available in the database to identify latest year.")
    return int(result[0])

def identify_previous_year(current_year: int) -> int:
    """Given a fiscal year, return the immediately preceding year that exists in the database."""
    result = _fetch_one(
        "SELECT MAX(fiscal_year) FROM foreign_cash WHERE fiscal_year < ?;",
        (current_year,),
    )
    if result is None or result[0] is None:
        raise ValueError(f"No previous year found before {current_year}.")
    return int(result[0])

def get_foreign_cash_amount(fiscal_year: int) -> float:
    """Return the amount (in billions USD) of cash, cash equivalents and marketable securities held by foreign subsidiaries for the given fiscal year."""
    result = _fetch_one(
        "SELECT amount_billion FROM foreign_cash WHERE fiscal_year = ?;", (fiscal_year,)
    )
    if result is None:
        raise ValueError(f"No foreign cash data available for fiscal year {fiscal_year}.")
    return float(result[0])

def calculate_difference(newer_amount: float, older_amount: float) -> float:
    """Compute the increase between two amounts (in billions) and round to one decimal place.
    A positive number means an increase; a negative number means a decrease."""
    return round(newer_amount - older_amount, 1)
