import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # all tools expect the db to live here

###############################################################################
# Helper (internal) – not exposed as a tool in the docstrings below            #
###############################################################################

def _fetch_amount_by_like(keyword: str) -> Union[float, None]:
    """Internal helper that returns the *first* amount whose description
    contains the supplied keyword (case-insensitive). Returns None if not
    found.
    """
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute(
        """
        SELECT amount
        FROM debt_items
        WHERE lower(description) LIKE '%' || lower(?) || '%'
        LIMIT 1
        """,
        (keyword,),
    )
    row = cur.fetchone()
    con.close()
    return None if row is None else float(row[0])

###############################################################################
# Exposed TOOLS                                                               #
###############################################################################

def get_current_maturities_amount() -> float:
    """Return the numeric value (first column, USD millions) for the line item
    labelled *current maturities of long-term debt*.
    """
    amt = _fetch_amount_by_like("current maturities of long-term debt")
    if amt is None:
        raise ValueError("Current maturities amount not found in DB")
    return amt


def get_total_long_term_debt_amount() -> float:
    """Return the numeric value (first column, USD millions) for the line item
    labelled *total long-term debt 2013 kmp*.
    """
    amt = _fetch_amount_by_like("total long-term debt 2013 kmp")
    if amt is None:
        raise ValueError("Total long-term debt amount not found in DB")
    return amt


def calculate_percentage(numerator: float, denominator: float, decimal_places: int = 1) -> str:
    """Given a numerator and denominator, return a percentage string truncated
    (toward zero) to the specified number of *decimal_places*.  Example:
    calculate_percentage(-1263.3, 10282.8, 1) -> "-12.2%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage")
    pct = numerator / denominator * 100
    factor = 10 ** decimal_places
    truncated = int(pct * factor) / factor  # truncate toward 0
    return f"{truncated}%"