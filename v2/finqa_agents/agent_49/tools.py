import sqlite3
from typing import List, Dict

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

######################
# Low-level helpers  #
######################

def _fetch_single_value(year: int, category: str) -> int:
    """Internal helper that retrieves a single numeric value (in thousands) for the
    given fiscal year and roll-forward category from the database.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM valuation_allowance_rollforward
        WHERE fiscal_year = ? AND category = ?
        """,
        (year, category),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No row found for year={year} & category='{category}'")
    return row[0]

######################
# Public tool APIs   #
######################

def list_years_with_category(category: str) -> List[int]:
    """Return a sorted list of fiscal years that have at least one entry for the
    specified roll-forward category (e.g., "beginning_balance")."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT fiscal_year
        FROM valuation_allowance_rollforward
        WHERE category = ?
        ORDER BY fiscal_year DESC
        """,
        (category,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years

def get_beginning_balance_year(year: int) -> int:
    """Return the beginning balance for the given fiscal year (in THOUSANDS)."""
    return _fetch_single_value(year, "beginning_balance")

def thousands_to_millions(amount_thousands: int) -> float:
    """Utility tool converting an amount expressed in thousands to its value in
    *whole* millions (rounded to the nearest integer)."""
    return round(amount_thousands / 1000)  # because 1,000 thousands = 1 million

def average(values: List[float]) -> float:
    """Compute the arithmetic average of the provided numeric list."""
    if not values:
        raise ValueError("Cannot compute average of empty list")
    return sum(values) / len(values)

#############################
# Higher-level convenience  #
#############################

def get_beginning_balances_for_years(years: List[int]) -> Dict[int, int]:
    """Return a mapping {year: beginning_balance_thousands} for the specified
    collection of fiscal years."""
    return {year: get_beginning_balance_year(year) for year in years}
