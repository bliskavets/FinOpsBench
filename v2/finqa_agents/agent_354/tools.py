import sqlite3
from statistics import mean
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location used by the generator


def _fetch_one(query: str, params: tuple):
    """Internal helper to run a query that returns a single row, single column."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in the database")
    return row[0]


def _fetch_all(query: str, params: tuple = ()):
    """Internal helper to run a query that returns all rows (single column)."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return [r[0] for r in rows]


# ------------------------------  Public tools  ------------------------------ #

def get_available_retirement_years() -> List[int]:
    """Return a list of years for which the company 401(k) matching contribution is stored."""
    years = _fetch_all("SELECT year FROM retirement_contributions ORDER BY year;", ())
    return years


def get_retirement_contribution_for_year(year: int) -> int:
    """Return the dollar amount (whole dollars) of the company's 401(k) matching contribution for the specified year."""
    amount = _fetch_one("SELECT amount FROM retirement_contributions WHERE year = ?;", (year,))
    return amount


def calculate_average(values: List[float]) -> float:
    """Return the arithmetic mean of a list of numeric values. Accepts ints or floats, returns float."""
    if not values:
        raise ValueError("Empty list provided to calculate_average tool")
    return float(mean(values))
