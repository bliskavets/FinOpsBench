import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _query_database(query: str, params: tuple):
    """Internal helper to safely query the sqlite DB and fetch all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def get_financial_item_amount(year: int, item: str) -> float:
    """
    Retrieve the numerical amount (in millions) of a specific balance-sheet item
    for a given fiscal year.

    Example use-case: obtain the working-capital figure for 2012.
    """
    rows = _query_database(
        "SELECT amount FROM balance_sheet WHERE year = ? AND item = ?",
        (year, item.lower()),
    )
    if not rows:
        raise ValueError(f"No data found for year {year} and item '{item}'.")
    # Primary-key uniqueness guarantees exactly one row
    return rows[0][0]


def list_years_with_item(item: str) -> List[int]:
    """
    Return a sorted list of fiscal years for which a given balance-sheet item
    is available. Useful when an agent first needs to discover what years exist
    before retrieving the actual values.
    """
    rows = _query_database(
        "SELECT DISTINCT year FROM balance_sheet WHERE item = ? ORDER BY year",
        (item.lower(),),
    )
    return [r[0] for r in rows]


def calculate_percentage_change(new_value: float, old_value: float) -> str:
    """
    Compute the percentage change from `old_value` to `new_value` and format the
    result with one decimal place followed by a percent sign. The function
    returns the formatted string so the agent can directly report it.

    Example: calculate_percentage_change(1079.8, 946.9) -> '14.0%'
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value must be non-zero for percentage change calculation.")
    pct = (new_value - old_value) / old_value * 100
    return f"{pct:.1f}%"