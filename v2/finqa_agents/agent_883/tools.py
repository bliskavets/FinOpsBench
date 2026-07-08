import os
import sqlite3
from typing import List, Tuple

DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################
# Tool 1: fetch_metric_amount
###############################################################

def fetch_metric_amount(year: int, metric: str) -> float:
    """
    Retrieve the numeric amount (in millions) that corresponds to a particular
    financial metric for a given year.

    Args:
        year (int): The fiscal year of interest, e.g. 2017.
        metric (str): The name of the metric, e.g. "total_deposits".

    Returns:
        float: The amount stored for the metric in the specified year.
    """
    query = """
        SELECT amount_millions
          FROM balance_overview
         WHERE year = ?
           AND metric = ?
        LIMIT 1;
    """

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, (year, metric))
        row = cur.fetchone()

    if row is None:
        raise ValueError(
            f"No entry found in balance_overview for metric='{metric}' and year={year}."
        )

    return float(row[0])

###############################################################
# Tool 2: compute_percentage_change
###############################################################

def compute_percentage_change(new_value: float, old_value: float, rounding: int = 1) -> str:
    """
    Compute the percentage change from an old value to a new value.

    The result is returned as a human-readable string with a percent sign, e.g.
    "-1.2%".

    Args:
        new_value (float): The value in the more recent period (numerator).
        old_value (float): The value in the prior period (denominator).
        rounding (int): Number of decimal places to round to (default = 1).

    Returns:
        str: The formatted percentage change string.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change with old_value = 0.")

    pct = (new_value - old_value) / old_value * 100.0
    pct_rounded = round(pct, rounding)

    # Convert -0.0 to 0.0 for nicer formatting
    if pct_rounded == -0.0:
        pct_rounded = 0.0

    return f"{pct_rounded}%"