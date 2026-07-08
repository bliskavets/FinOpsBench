import sqlite3
from typing import List

# Path to the SQLite database that synthetic_db_generator.py creates.
DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> float:
    """Helper that executes a SELECT returning a single REAL value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query – check parameters.")
    return float(row[0])


def list_obligation_categories() -> List[str]:
    """
    Return a list with the names of all contractual-obligation categories
    stored in the finance database.
    """
    query = "SELECT category FROM contractual_obligations"
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_contractual_obligation_amount(category: str) -> float:
    """
    Given a contractual-obligation category (e.g. "long-term debt", "total"),
    return the associated amount (in millions of dollars).
    """
    query = "SELECT amount FROM contractual_obligations WHERE category = ?"
    return _fetch_single_value(query, (category,))


def compute_percentage_part_of_total(part: float, total: float) -> str:
    """
    Compute what percentage the *part* value represents of *total* and return
    a formatted string with one decimal place followed by the percent symbol,
    e.g. "71.9%".
    """
    if total == 0:
        raise ValueError("Total cannot be zero when calculating a percentage.")
    percentage = (part / total) * 100
    return f"{percentage:.1f}%"