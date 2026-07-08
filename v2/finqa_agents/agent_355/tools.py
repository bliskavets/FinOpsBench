import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

def _get_connection():
    """Internal helper to create a SQLite connection to the finance DB."""
    return sqlite3.connect(DB_PATH)


def list_available_years() -> List[int]:
    """
    Return the list of years for which bad-debt allowance information is stored.
    The years are sorted in descending order (most recent first).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM bad_debt_allowance ORDER BY year DESC;")
        rows = cur.fetchall()
        return [r[0] for r in rows]


def get_allowance_balance(year: int) -> int:
    """
    For a given fiscal year return the bad-debt allowance balance at 31-Dec.
    The amount is expressed in thousands of U.S. dollars (integer).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT balance_thousand FROM bad_debt_allowance WHERE year = ?;",
            (year,),
        )
        res = cur.fetchone()
        if res is None:
            raise ValueError(f"No balance found for year {year}")
        return res[0]


def compute_average(values: List[int]) -> int:
    """
    Compute and return the arithmetic mean of the provided integer values.
    The result is rounded to the nearest integer using standard rounding rules.
    """
    if not values:
        raise ValueError("Value list for average computation is empty")
    return int(round(sum(values) / len(values)))