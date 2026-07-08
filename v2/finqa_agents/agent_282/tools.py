import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# -----------------------------
# Low-level DB helper (internal)
# -----------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper: run a read-only query against the SQLite db and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# -----------------------------
# Public tools available to the agent
# -----------------------------

def get_available_expense_years(category: str) -> List[int]:
    """
    Return a list of all years for which the specified expense category exists in the database.

    Parameters
    ----------
    category: str
        Expense category name (e.g., "contingent_rent").

    Returns
    -------
    List[int]
        Sorted list of years that have a record for the given category.
    """
    rows = _query_db(
        "SELECT year FROM lease_expenses WHERE category = ? ORDER BY year ASC;",
        (category,),
    )
    return [r[0] for r in rows]


def get_expense_amount(category: str, year: int) -> float:
    """
    Return the expense amount (in millions of dollars) for a given category and year.

    Parameters
    ----------
    category: str
        Expense category (e.g., "contingent_rent").
    year: int
        Calendar year (e.g., 2011).

    Returns
    -------
    float
        Expense amount in millions. Raises ValueError if the entry is not found.
    """
    rows = _query_db(
        "SELECT amount_millions FROM lease_expenses WHERE category = ? AND year = ?;",
        (category, year),
    )
    if not rows:
        raise ValueError(f"No data for category '{category}' in year {year}.")
    return float(rows[0][0])


def calculate_percentage_increase(old_value: float, new_value: float) -> str:
    """
    Calculate the percentage increase from old_value to new_value.

    The result is formatted as a percentage string without decimal places when the
    percentage is effectively an integer; otherwise two decimal places are shown.

    Parameters
    ----------
    old_value: float
        The starting (earlier) value.
    new_value: float
        The ending (later) value.

    Returns
    -------
    str
        Percentage increase, e.g., "80%" or "12.34%".
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    pct = (new_value - old_value) / old_value * 100.0
    if abs(pct - round(pct)) < 1e-6:
        return f"{int(round(pct))}%"
    return f"{pct:.2f}%"


__all__ = [
    "get_available_expense_years",
    "get_expense_amount",
    "calculate_percentage_increase",
]