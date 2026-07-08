import sqlite3
from datetime import datetime
from typing import Union

_DB_PATH = "synthetic_finance.db"  # default path created by synthetic_db_generator.py


# -----------------------------------------------------------------------------
# Utility (internal) helpers – NOT exposed as tools
# -----------------------------------------------------------------------------

def _get_connection():
    """Internal helper that returns a read-only SQLite connection.
    For simplicity, we just open the DB in the default location.
    """
    conn = sqlite3.connect(_DB_PATH)
    return conn


# -----------------------------------------------------------------------------
# TOOL 1: date conversion helper
# -----------------------------------------------------------------------------

def convert_natural_date_to_iso(date_str: str) -> str:
    """
    Convert a human-readable date like "may 31 2012" or "December 31 2017" to the
    ISO format "YYYY-MM-DD" that is used inside the database.

    The function is case-insensitive and tolerates extra whitespace.
    """
    # Normalise spacing and capitalisation so that strptime can handle it
    cleaned = " ".join(date_str.strip().split()).title()  # "May 31 2012"
    try:
        dt = datetime.strptime(cleaned, "%B %d %Y")
    except ValueError as exc:
        raise ValueError(f"Unsupported date format: {date_str}") from exc
    return dt.strftime("%Y-%m-%d")


# -----------------------------------------------------------------------------
# TOOL 2: fetch cumulative value for a company at a specific date
# -----------------------------------------------------------------------------

def get_cumulative_value(company: str, iso_date: str) -> Union[float, None]:
    """
    Retrieve the cumulative value of a given company's stock (e.g.,
    "Global Payments") that is stored in the database for a specific date in
    ISO format (YYYY-MM-DD).

    Returns
    -------
    float | None
        The cumulative value if present, otherwise None.
    """
    query = (
        "SELECT cumulative_value FROM stock_prices "
        "WHERE company = ? AND price_date = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (company, iso_date))
        row = cur.fetchone()
    return None if row is None else float(row[0])


# -----------------------------------------------------------------------------
# TOOL 3: compute total return based on two cumulative values
# -----------------------------------------------------------------------------

def calculate_total_return(initial_investment: float, start_cum_value: float, end_cum_value: float) -> int:
    """
    Given an `initial_investment` amount and the cumulative values of the
    investment at the start and end dates, compute the total *absolute profit*.
    The profit is rounded to the nearest whole dollar and returned as an int.

    Formula:  profit = initial_investment * (end / start - 1)
    """
    if start_cum_value <= 0:
        raise ValueError("Start cumulative value must be positive.")
    profit = initial_investment * (end_cum_value / start_cum_value - 1)
    return int(round(profit))


__all__ = [
    "convert_natural_date_to_iso",
    "get_cumulative_value",
    "calculate_total_return",
]