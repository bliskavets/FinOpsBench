import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # All tools assume the database is located here


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes a scalar SELECT and returns the first column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# -----------------------------------------------------------------------------
# Main tools that an agent can invoke
# -----------------------------------------------------------------------------

def get_theme_parks_revenue(year: int) -> float:
    """Return the Theme Parks segment revenue (in millions USD) for the given year."""
    query = "SELECT revenue FROM theme_parks_financials WHERE year = ?;"
    value = _fetch_single_value(query, (year,))
    if value is None:
        raise ValueError(f"No revenue data found for year {year}")
    return value


def get_theme_parks_operating_income(year: int) -> float:
    """Return the Theme Parks segment operating income before depreciation and amortization (in millions USD) for the given year."""
    query = "SELECT operating_income_before_depr_amort FROM theme_parks_financials WHERE year = ?;"
    value = _fetch_single_value(query, (year,))
    if value is None:
        raise ValueError(f"No operating income data found for year {year}")
    return value


def calculate_percentage(numerator: float, denominator: float, round_to_whole: bool = True) -> str:
    """Compute the percentage represented by numerator/denominator.

    If round_to_whole is True (default), the result is rounded to the nearest whole
    number and returned as a string with the '%' symbol appended. Otherwise, the
    value is returned with two decimal places.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating a percentage.")

    percentage = (numerator / denominator) * 100
    if round_to_whole:
        percentage = round(percentage)
        return f"{percentage}%"
    else:
        return f"{percentage:.2f}%"