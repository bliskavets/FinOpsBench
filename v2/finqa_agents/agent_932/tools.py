import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default location where the generator creates the DB


def _query_single_value(query: str, params: tuple) -> Union[float, None]:
    """Internal helper to safely fetch a single (first column) value from the DB."""
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        con.close()


def get_long_term_debt_carrying_value(year: int) -> float:
    """
    Return the carrying value (in millions USD) of the company's long-term debt
    excluding current portion for the specified fiscal year (e.g., 2011, 2012).
    """
    value = _query_single_value(
        "SELECT carrying_value FROM long_term_debt WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No carrying value found for year {year}")
    return float(value)


def compute_percentage_difference(new_value: float, reference_value: float) -> float:
    """
    Compute the percentage difference between two numeric values.

    The result is calculated as:
        ((new_value - reference_value) / reference_value) * 100
    and returned as a float (not rounded).
    """
    if reference_value == 0:
        raise ZeroDivisionError("Reference value is zero; cannot compute percentage difference.")
    return ((new_value - reference_value) / reference_value) * 100
