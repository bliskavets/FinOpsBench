import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

#############################
# Low-level helpers (private)
#############################

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Execute a SELECT that returns a single (numeric) cell."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        if row is None:
            return None
        return row[0]
    finally:
        conn.close()

#############################
# Public tools
#############################

def get_personal_injury_expense(year: int) -> float:
    """
    Return the company-wide personal-injury related expense (in million USD)
    for the requested calendar *year*.
    """
    value = _fetch_one(
        "SELECT expense_musd FROM personal_injury_expenses WHERE year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"No personal-injury expense found for year {year}.")
    return float(value)


def get_personal_injury_accrued_liability(year: int) -> float:
    """
    Return the accrued liability (in million USD) associated with future
    personal-injury claims that the company recorded as of December 31 of the
    requested *year*.
    """
    value = _fetch_one(
        "SELECT liability_musd FROM personal_injury_accrued_liabilities WHERE year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"No personal-injury accrued liability found for year {year}.")
    return float(value)


def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """
    Compute *numerator / denominator* and round the result to the requested
    number of *decimals* (defaults to 2).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero while computing ratio.")
    ratio = numerator / denominator
    return round(ratio, decimals)
