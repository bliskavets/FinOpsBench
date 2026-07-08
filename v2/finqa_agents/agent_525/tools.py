import sqlite3
import os
from typing import List, Tuple

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

###########################################################################
# Tool layer (step-3, minimal environment)                                #
###########################################################################
#                                                                          #
# These helper functions act as the *only* interface an agent will have    #
# to the underlying SQLite database that holds the synthetic SG&A rent     #
# figures.  Direct SQL access is intentionally disallowed – the agent must #
# reason with these abstractions.                                          #
###########################################################################

def _execute_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper – runs a read-only query against the finance DB."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

# ----------------------------------------------------------------------- #
# Public tools                                                            #
# ----------------------------------------------------------------------- #

def get_rent_expense(year: int) -> float:
    """
    Retrieve the SG&A rent expense for a given fiscal year.
    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2014).
    Returns
    -------
    float
        Rent expense expressed in millions of U.S. dollars.
    """
    rows = _execute_query(
        "SELECT amount_million FROM rent_expense WHERE year = ?", (year,)
    )
    if not rows:
        raise ValueError(f"No rent-expense data found for year {year}.")
    return float(rows[0][0])

def calculate_percentage_change(previous_amount: float, new_amount: float) -> float:
    """
    Calculate the percentage change between two monetary amounts.
    The result is (new − old) / old × 100.
    Parameters
    ----------
    previous_amount : float
        The baseline amount (denominator).
    new_amount : float
        The subsequent amount (numerator part).
    Returns
    -------
    float
        Percentage change, **not rounded** – caller may format as desired.
    """
    if previous_amount == 0:
        raise ZeroDivisionError("Previous amount is zero; cannot compute percentage change.")
    return (new_amount - previous_amount) / previous_amount * 100.0
