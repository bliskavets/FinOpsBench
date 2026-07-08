import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to run a query that returns a single float (or None)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_unrecognized_tax_balance(year: int) -> float:
    """
    Return the balance (in millions) of the gross liability for unrecognized tax
    benefits at the end of the specified year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2016, 2017).

    Returns
    -------
    float
        Balance at end of year (in millions).
    """
    value = _fetch_single_value(
        "SELECT balance_end_of_year_mil FROM unrecognized_tax_benefits WHERE year = ?",
        (year,),
    )
    if value is None:
        raise ValueError(f"No balance data found for year {year}.")
    return value


def calculate_percentage_change(new_value: float, old_value: float, round_to: int = 1) -> float:
    """
    Compute the percentage change from old_value to new_value.

    Parameters
    ----------
    new_value : float
        The value for the newer period (e.g., 2017 balance).
    old_value : float
        The value for the older period (e.g., 2016 balance).
    round_to : int, optional
        Number of decimal places to round the result to (default is 1).

    Returns
    -------
    float
        Percentage change, rounded to the specified decimals. Includes sign.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, round_to)
