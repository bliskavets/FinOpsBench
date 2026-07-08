import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ----------------------------- DATABASE ACCESS HELPERS -----------------------------

def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    """Internal helper for executing a SELECT that is expected to return one row."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ----------------------------------- TOOLS ----------------------------------------

def get_available_reserve_years() -> List[int]:
    """
    Return a list of years for which gross reserve data is stored.
    This helps an agent discover what years can be queried next.
    """
    rows = _fetchone("SELECT GROUP_CONCAT(year) FROM gross_reserves")
    if rows and rows[0]:
        return [int(y) for y in rows[0].split(",")]
    return []

def get_gross_reserve_for_year(year: int) -> float:
    """
    Given a calendar year, return the recorded gross reserve amount (in millions).
    Example usage: amount_2012 = get_gross_reserve_for_year(2012)
    """
    row = _fetchone("SELECT amount FROM gross_reserves WHERE year = ?", (year,))
    if row is None:
        raise ValueError(f"No gross reserve information for year {year}")
    return float(row[0])

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Calculate the percentage change from old_value to new_value.
    Positive results mean growth, negative mean decline.
    Returned value is *not* rounded.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change when the old value is zero.")
    return (new_value - old_value) / old_value * 100.0
