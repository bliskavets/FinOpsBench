import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

###############################
# Low-level data access tools #
###############################

def get_financial_amount(category: str, year: int) -> Union[int, float]:
    """
    Retrieve the numeric amount (in thousands of USD) for a given expense/revenue category
    and fiscal year.

    Parameters
    ----------
    category : str
        Financial statement line item written in snake_case, e.g. "research_and_development".
    year : int
        Fiscal year of interest (e.g. 2019).

    Returns
    -------
    number : int | float
        The amount stored in the database for the provided inputs.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount FROM financials
        WHERE category = ? AND year = ?
        """,
        (category, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data found for category '{category}' in year {year}.")
    return row[0]

#################################
# Mid-level analytical utilities #
#################################

def calculate_growth_rate(current_amount: Union[int, float], previous_amount: Union[int, float]) -> float:
    """
    Calculate the year-over-year growth rate between two numeric values.

    The returned value is expressed as a decimal fraction (e.g., -0.075 for –7.5 %).
    """
    if previous_amount == 0:
        raise ZeroDivisionError("Previous amount is zero; growth rate undefined.")
    return (current_amount - previous_amount) / previous_amount

##################
# Helper printer #
##################

def format_percentage(value: float) -> str:
    """Convert a decimal growth value into a human-readable percentage string with one decimal."""
    sign = "" if value < 0 else "+"
    return f"{sign}{value * 100:.1f}%"