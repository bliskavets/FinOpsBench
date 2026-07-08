import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default path; test harness will create the DB here.

def _fetch_single_value(query: str, params: tuple):
    """Internal helper to run a scalar SQL query and return the first column of the first row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned from database for query: %s" % query)
    return row[0]


def get_noninterest_income_for_year(year: int) -> int:
    """
    Retrieve the non-interest income (in millions) for a specific fiscal year.

    Args:
        year: Four-digit integer year (e.g., 2013).
    Returns:
        Integer amount in millions corresponding to that year’s non-interest income.
    """
    query = "SELECT amount_millions FROM noninterest_income WHERE year = ?;"
    return int(_fetch_single_value(query, (year,)))


def add_numbers(numbers: List[int]) -> int:
    """
    Utility tool that returns the arithmetic sum of a list of integers.

    Designed so an agent must collect separate figures first, then combine them
    to obtain a total.

    Args:
        numbers: List of integer values to be added.
    Returns:
        Integer representing the sum of the provided numbers.
    """
    return sum(numbers)