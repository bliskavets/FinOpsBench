import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _query_single_value(query: str, params: tuple):
    """Utility: execute a query that should return a single value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    if row is None or row[0] is None:
        raise ValueError("No data found for supplied parameters.")
    return float(row[0])


def get_operating_revenue(segment: str, year: int) -> float:
    """
    Retrieve the operating revenue (in millions) for a given business segment and year.

    Parameters
    ----------
    segment : str
        The name of the business segment (e.g., "treasury services").
    year : int
        The fiscal year of interest (e.g., 2003).

    Returns
    -------
    float
        The operating revenue value in millions of USD.
    """
    query = (
        "SELECT amount_millions FROM operating_revenue "
        "WHERE lower(segment) = lower(?) AND year = ? LIMIT 1;"
    )
    return _query_single_value(query, (segment, year))


def calculate_percentage(part_value: float, whole_value: float, decimals: int = 1) -> str:
    """
    Calculate what percentage `part_value` is of `whole_value` and format it as a string.

    Parameters
    ----------
    part_value : float
        The numerator in the percentage calculation.
    whole_value : float
        The denominator in the percentage calculation.
    decimals : int, optional
        Number of decimal places to round the result to (default is 1).

    Returns
    -------
    str
        A string representation like "48.3%".
    """
    if whole_value == 0:
        raise ZeroDivisionError("whole_value cannot be zero when calculating a percentage.")
    percentage = round(part_value / whole_value * 100, decimals)
    format_string = "{:." + str(decimals) + "f}%"
    return format_string.format(percentage)


def list_available_segments(year: int = None) -> List[str]:
    """
    Return a list of all business segments present in the database, optionally filtered by year.

    This tool is not strictly necessary for solving the main task, but it can help an agent
    discover valid segment names to use with get_operating_revenue.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        if year is None:
            cur.execute("SELECT DISTINCT segment FROM operating_revenue;")
        else:
            cur.execute("SELECT DISTINCT segment FROM operating_revenue WHERE year = ?;", (year,))
        rows = cur.fetchall()
    return [row[0] for row in rows]