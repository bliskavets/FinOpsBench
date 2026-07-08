import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path created by synthetic_db_generator.py


def _fetch_single_amount(item: str, year: int) -> float:
    """Internal helper that runs a parameterised SQL query and returns the amount.
    It raises a ValueError if the combination of (item, year) does not exist or is not unique.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT amount FROM balance_sheet_data
            WHERE item = ? AND year = ?
            """,
            (item, year),
        )
        rows = cursor.fetchall()
        if len(rows) != 1:
            raise ValueError(
                f"Expected exactly one record for item='{item}', year={year}, but found {len(rows)}."
            )
        return float(rows[0][0])
    finally:
        conn.close()


# ------------- Public Tools -------------

def get_amount_for_item_year(item_name: str, year: int) -> float:
    """Return the numeric amount (as float) for a given financial statement item in a specific year.

    Example:
        get_amount_for_item_year("short-term borrowings", 2014) -> 107.2
    """
    return _fetch_single_amount(item_name, year)


def calculate_average(values: List[float]) -> float:
    """Given a list of numbers, return the arithmetic mean rounded to 2 decimals.

    The rounding is done to facilitate comparison with reported figures that are often
    presented with two decimal precision in millions.
    """
    if not values:
        raise ValueError("The input list for calculate_average must not be empty.")
    avg = sum(values) / len(values)
    return round(avg, 2)


__all__ = [
    "get_amount_for_item_year",
    "calculate_average",
]