import sqlite3
import os
from typing import Optional

# Path to the synthetic sqlite database. Allows override through an env variable so that
# the evaluation harness can relocate the DB if needed.
DB_PATH: str = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Helper(s)
###############################################################################

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that runs a SELECT returning a single REAL column value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

###############################################################################
# Public tools provided to the agent.
###############################################################################

def get_total_current_liabilities(year: int) -> float:
    """
    Retrieve Snap-on's total current liabilities for a specified fiscal year.

    Args:
        year (int): The fiscal year of interest (e.g. 2007).

    Returns:
        float: Total current liabilities in millions of USD (absolute value).
    """
    value = _fetch_single_value(
        """
        SELECT amount_millions
        FROM balance_sheet
        WHERE fiscal_year = ?
          AND LOWER(line_item) = 'total current liabilities'
        """,
        (year,),
    )
    if value is None:
        raise ValueError(f"Total current liabilities for year {year} not found in database.")
    return float(value)


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Calculate the percentage change from `old_value` to `new_value`.

    Formula: ((new - old) / old) * 100

    A negative result indicates a decrease, a positive result indicates an increase.

    Args:
        new_value (float): The newer data point (e.g. 2007 figure).
        old_value (float): The older data point (e.g. 2006 figure).

    Returns:
        float: Percentage change rounded to one decimal place.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    # Round to a single decimal so that the agent can directly render the final answer.
    return round(pct, 1)
