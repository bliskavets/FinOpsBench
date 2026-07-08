import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default path where the synthetic DB is stored


def _fetch_single_value(year: int, column: str, db_path: str = DB_PATH) -> float:
    """Internal helper to fetch a single numeric value for a given year/column."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(f"SELECT {column} FROM reinsurance_premiums WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data found for year {year}.")
    return float(row[0])


def get_direct_amount_for_year(year: int, db_path: str = DB_PATH) -> float:
    """
    Return the direct amount of premiums (in millions of USD) for the specified year.
    Example usage:  get_direct_amount_for_year(2008) -> 16087.0
    """
    return _fetch_single_value(year, "direct_amount", db_path)


def get_ceded_amount_for_year(year: int, db_path: str = DB_PATH) -> float:
    """
    Return the amount of premiums ceded to other companies (in millions of USD) for the specified year.
    Example usage:  get_ceded_amount_for_year(2008) -> 6144.0
    """
    return _fetch_single_value(year, "ceded_to_other", db_path)


def compute_ratio(numerator: Union[int, float], denominator: Union[int, float], precision: int = 2) -> float:
    """
    Compute the ratio `numerator / denominator` and round it to the given precision.

    The function guards against division by zero and always returns a float.
    Example usage: compute_ratio(16087.0, 6144.0) -> 2.62
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    return round(float(numerator) / float(denominator), precision)


__all__ = [
    "get_direct_amount_for_year",
    "get_ceded_amount_for_year",
    "compute_ratio",
]