import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

##############################################
# Helper for internal DB connection handling #
##############################################

def _fetch_value(query: str, params: tuple):
    """Internal helper that executes a single SELECT query and returns the first column of the first row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data found for the given parameters")
    return row[0]

##############################################
# Public tools exposed to the agent          #
##############################################

def list_loan_categories_for_year(year: int) -> List[str]:
    """
    Return a list of loan categories that have recorded amounts for the specified fiscal year.
    Example:
        >>> list_loan_categories_for_year(2016)
        ['corporate loans',
         'loans to private wealth management clients',
         'loans backed by commercial real estate',
         ...]
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT category
        FROM loans_receivable
        WHERE fiscal_year = ?
        ORDER BY category
        """,
        (year,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_loan_amount(category: str, year: int) -> float:
    """
    Retrieve the amount (in millions of dollars) for the given loan category and fiscal year.
    The function raises ValueError if the category for that year does not exist.

    Example:
        >>> get_loan_amount('loans backed by commercial real estate', 2016)
        4761.0
    """
    amount = _fetch_value(
        """
        SELECT amount_millions
        FROM loans_receivable
        WHERE LOWER(category) = LOWER(?) AND fiscal_year = ?
        """,
        (category, year),
    )
    return float(amount)


def compute_percentage(part: float, whole: float, rounding: str = "round") -> float:
    """
    Compute a percentage given a part and a whole.
    When rounding == "round", the returned percentage is rounded to the nearest whole number.
    Any other value for `rounding` returns an unrounded float.

    Example:
        >>> compute_percentage(50, 200)
        25.0
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage")
    pct = (part / whole) * 100.0
    if rounding == "round":
        return round(pct)
    return pct
