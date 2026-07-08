import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Helper – run a SQL query that must return at most one row/one column.
    Returns the integer value or None if not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# ----------------------------  TOOLS  ----------------------------------

def get_class_a_balance(year: int) -> int:
    """Return the number of Class A common shares outstanding for the given year-end.
    Example: get_class_a_balance(2017) -> 422208
    """
    result = _fetch_single_value(
        "SELECT class_a_balance FROM share_balances WHERE year = ?", (year,)
    )
    if result is None:
        raise ValueError(f"No Class A balance found for year {year}")
    return result


def get_class_b_balance(year: int) -> int:
    """Return the number of Class B common shares outstanding for the given year-end.
    Example: get_class_b_balance(2017) -> 706985
    """
    result = _fetch_single_value(
        "SELECT class_b_balance FROM share_balances WHERE year = ?", (year,)
    )
    if result is None:
        raise ValueError(f"No Class B balance found for year {year}")
    return result


def calculate_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Compute numerator / denominator as a percentage string rounded to the specified
    number of decimals. Returns a string like "59.7%".
    The calculation follows standard financial rounding (half away from zero).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage")
    value = round((numerator / denominator) * 100.0 + 1e-8, decimals)
    return f"{value}%"