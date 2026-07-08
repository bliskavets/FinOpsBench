import sqlite3
from typing import Union

# Default location of the synthetic DB that the generator creates.
DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple = ()) -> float:
    """Helper to run a SELECT that returns a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for the given query parameters.")
    return float(row[0])


def get_specialty_segment_sales(year: int) -> float:
    """
    Returns total sales (in millions of dollars) for the Specialty Businesses
    & Other segment for the specified year.
    """
    query = "SELECT sales_millions FROM specialty_segment_sales WHERE year = ?"
    return _fetch_single_value(query, (year,))


def get_chemical_segment_sales(year: int) -> float:
    """
    Returns sales attributed to the Chemicals business (in millions of dollars)
    for the specified year.
    """
    query = "SELECT sales_millions FROM chemical_segment_sales WHERE year = ?"
    return _fetch_single_value(query, (year,))


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """
    Calculates the percentage that `numerator` constitutes of `denominator`,
    rounded to the nearest whole number, and returns it as a string with a
    trailing percent sign (e.g., "60%").
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating percentage.")
    return f"{round((numerator / denominator) * 100)}%"