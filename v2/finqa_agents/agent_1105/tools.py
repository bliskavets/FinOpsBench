import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default path where the DB generator stores the file


def get_balances_between_years(start_year: int, end_year: int) -> List[Tuple[int, int]]:
    """
    Retrieve the money-pool balances (in thousands of dollars) for each year in the inclusive
    range [start_year, end_year].

    Returns a list of tuples of the form (year, amount_thousands).
    Positive amounts represent receivables, while negative amounts represent payables.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year, amount_thousands
            FROM money_pool_balances
            WHERE year BETWEEN ? AND ?
            ORDER BY year;
            """,
            (start_year, end_year),
        )
        rows = cur.fetchall()
    finally:
        conn.close()
    return [(row[0], row[1]) for row in rows]


def convert_thousands_to_millions(amount_thousands: int) -> float:
    """
    Convert an amount expressed in thousands of dollars to millions of dollars.

    Example: 63191 (thousand) -> 63.191 (million)
    """
    return amount_thousands / 1000.0
