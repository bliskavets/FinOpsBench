import sqlite3
from typing import Dict

_DB_PATH = "synthetic_finance.db"  # all tools will look for the database at this location


def _query_single_value(year: int, item_key: str) -> float:
    """Internal helper that returns the amount (in millions) for a specific item in a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2013)
    item_key : str
        Canonical key stored in the database (e.g. "labor_related_deemed_claim")

    Returns
    -------
    float
        Amount in millions USD.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM reorganization_items
            WHERE fiscal_year = ? AND item_name = ?
            LIMIT 1;
            """,
            (year, item_key),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No record found for {item_key} in {year}.")
        return float(row[0])
    finally:
        conn.close()


# ------------------------- Public Tools ------------------------- #


def get_labor_related_deemed_claim_2013() -> float:
    """Return the 2013 labor-related deemed claim amount (in millions USD)."""
    return _query_single_value(2013, "labor_related_deemed_claim")


def get_total_reorganization_items_2013() -> float:
    """Return the 2013 total reorganization items amount (in millions USD)."""
    return _query_single_value(2013, "total_reorganization_items")


def compute_percentage(numerator: float, denominator: float, precision: int = 1) -> str:
    """Compute *numerator ÷ denominator × 100* and format as a percentage string.

    The result is rounded to the requested number of decimal places.

    Parameters
    ----------
    numerator : float
        The value that forms the numerator (e.g. 1733)
    denominator : float
        The value that forms the denominator (e.g. 2655)
    precision : int, optional
        Number of decimal places to include (default: 1)

    Returns
    -------
    str
        Formatted percentage string, e.g. "65.3%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    percent_value = numerator / denominator * 100
    format_spec = f"{{:.{precision}f}}%"
    return format_spec.format(percent_value)


# Utility to expose tool list for agent frameworks (optional)
__all__ = [
    "get_labor_related_deemed_claim_2013",
    "get_total_reorganization_items_2013",
    "compute_percentage",
]