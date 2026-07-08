import sqlite3
from typing import Dict

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper for internal use (NOT exposed as a tool to the agent)
# ---------------------------------------------------------------------------

def _query_single_amount(year: int, item_key: str) -> float:
    """Internal helper that fetches a single numeric amount from the DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM   balance_sheet
            WHERE  year = ? AND item = ?;
            """,
            (year, item_key),
        )
        row = cur.fetchone()
    finally:
        conn.close()

    if row is None:
        raise ValueError(
            f"No record found for item='{item_key}' in year={year} in the synthetic DB."
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# TOOLS AVAILABLE TO THE AGENT
# ---------------------------------------------------------------------------

def get_cash_equivalents_balance(year: int) -> float:
    """
    Return the balance (in millions of USD) of the line item
    "cash, cash equivalents and marketable securities" for a given fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year for which to retrieve the balance.

    Returns
    -------
    float
        The amount in millions of USD.
    """
    key = "cash_cash_equivalents_and_marketable_securities"
    return _query_single_amount(year, key)


def calculate_percentage_change(current_value: float, previous_value: float) -> float:
    """
    Calculate the percentage change from a previous numeric value to a current
    numeric value.

    Formula:  (current - previous) / previous * 100

    The result keeps the sign, so a negative value represents a decline.
    """
    if previous_value == 0:
        raise ZeroDivisionError("Previous value is 0; cannot compute percentage change.")

    return (current_value - previous_value) / previous_value * 100.0


def format_as_percentage(value: float, decimals: int = 1) -> str:
    """
    Format a numeric percentage (e.g., -36.584) into a human-readable string
    with the requested number of decimal places and a percent sign.

    Example:  format_as_percentage(-36.584, 1) -> "-36.6%"
    """
    return f"{value:.{decimals}f}%"