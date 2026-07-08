import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: tuple):
    """Internal helper to run a read-only query against the sqlite DB and return fetched rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_financial_categories() -> List[str]:
    """
    Return a list of all unique financial categories stored in the database.
    Useful as a discovery step when the agent does not know exact category names.
    """
    rows = _query_db("SELECT DISTINCT category FROM financials", tuple())
    return [r[0] for r in rows]


def get_amount_for_category_year(category: str, year: int) -> float:
    """
    Retrieve the numeric amount for a given financial category in a specific year.
    Example usage: get_amount_for_category_year("cash provided by operating activities", 2007)
    """
    rows = _query_db(
        "SELECT amount FROM financials WHERE category = ? AND year = ?", (category, year)
    )
    if not rows:
        raise ValueError(f"No data for category '{category}' in year {year}.")
    # There should be exactly one row, return the amount as float
    return float(rows[0][0])


def calculate_percentage_change(previous_amount: float, current_amount: float) -> float:
    """
    Calculate the percentage change from previous_amount to current_amount.
    The result is rounded to one decimal place. Positive values indicate growth.
    Formula: ((current - previous) / previous) * 100
    """
    if previous_amount == 0:
        raise ZeroDivisionError("Previous amount is zero; cannot compute percentage change.")
    pct = (current_amount - previous_amount) / previous_amount * 100.0
    # Round to one decimal to align with financial reporting precision
    return round(pct, 1)
