import sqlite3
from typing import Dict, List

DB_PATH = "synthetic_finance.db"  # default path created by the DB generator

############################################################
# Tool 1
############################################################

def get_restricted_stock_compensation(year: int) -> float:
    """
    Return the total compensation expense for restricted stock for the
    specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2008).

    Returns
    -------
    float
        Dollar amount in *millions* recognised as compensation expense for
        restricted stock during the given fiscal year.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_million FROM restricted_stock_compensation WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No compensation data found for year {year}.")
        return float(row[0])

############################################################
# Tool 2
############################################################

def compute_percentage_of_amount(amount_million: float, percentage: float) -> float:
    """
    Compute a percentage of a monetary amount (both expressed in millions).

    Example: If `amount_million` is 5.7 and `percentage` is 20, the function
    returns 1.14.

    Parameters
    ----------
    amount_million : float
        The base monetary value expressed in millions.
    percentage : float
        Percentage to apply (e.g., pass 20 for 20%).
    """
    return round(amount_million * (percentage / 100.0), 4)  # keep more precision here

############################################################
# Tool 3
############################################################

def format_million_amount(amount_million: float, precision: int = 2) -> str:
    """
    Format a monetary amount expressed in millions into a human-readable
    string of the form "$ X.XX million".

    By default the output is rounded to `precision` decimal places.
    """
    formatted = f"$ {amount_million:.{precision}f} million"
    return formatted

############################################################
# Auxiliary / convenience tool (optional, may help exploration)
############################################################

def list_available_years() -> List[int]:
    """
    Return a list of fiscal years for which compensation data exists in the
    database. This can be useful for exploration or validation purposes.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM restricted_stock_compensation ORDER BY year DESC;")
        return [int(r[0]) for r in cur.fetchall()]