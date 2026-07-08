import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default path where the DB generator stores the database

# -----------------------------------------------------------------------------
# Internal helper (not exposed as a tool) --------------------------------------
# -----------------------------------------------------------------------------

def _fetch_amount(category: str, year: int) -> float:
    """Low-level helper to fetch a single amount (in millions) from the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM operating_expenses
        WHERE category = ? AND year = ?
        """,
        (category.lower(), year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No entry found for category='{category}' and year={year}.")
    return float(row[0])

# -----------------------------------------------------------------------------
# Public tools ----------------------------------------------------------------
# -----------------------------------------------------------------------------

def get_non_cash_expense(year: int) -> float:
    """Retrieve the non-cash expense (depreciation) for the specified year in millions.

    Parameters
    ----------
    year : int
        Fiscal year, e.g. 2014.

    Returns
    -------
    float
        Dollar amount (in millions) of depreciation for the given year.
    """
    return _fetch_amount("depreciation", year)


def get_total_operating_expense(year: int) -> float:
    """Retrieve the total operating expenses for the specified year in millions.

    Parameters
    ----------
    year : int
        Fiscal year, e.g. 2014.

    Returns
    -------
    float
        Dollar amount (in millions) representing total operating expenses.
    """
    return _fetch_amount("total", year)


def compute_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Compute the percentage share of *numerator* relative to *denominator*.

    This is a generic math helper intentionally separated to require a second
    reasoning step after data retrieval.

    Returns
    -------
    float
        The percentage value (e.g. 12.5 for 12.5%).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero to compute percentage.")
    return (numerator / denominator) * 100.0
