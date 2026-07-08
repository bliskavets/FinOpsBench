import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # all tools assume the default location created by the db generator


def _fetch_single_amount(item_key: str) -> int:
    """Internal helper to fetch a single allocation item's amount from the database.

    The function raises a ValueError if the requested key does not exist.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM allocation_items WHERE name = ?", (item_key,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Allocation item '{item_key}' not found in DB.")
        return row[0]
    finally:
        conn.close()


# ------------------------- PUBLIC TOOLS -------------------------

def get_goodwill_amount() -> int:
    """Return the goodwill amount (in thousands of USD) recorded in the purchase allocation."""
    return _fetch_single_amount("goodwill")


def get_total_purchase_allocation() -> int:
    """Return the total purchase allocation amount (in thousands of USD)."""
    return _fetch_single_amount("total_purchase_allocation")


def calculate_percentage(numerator: int, denominator: int) -> str:
    """Calculate `numerator / denominator` as a whole percentage and return it as a string with a '%' sign.

    Example: calculate_percentage(2, 5) -> '40%'
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage.")
    perc = round((numerator / denominator) * 100)
    return f"{perc}%"


def list_allocation_items() -> List[Tuple[str, int]]:
    """Return a list of all allocation item names with their amounts (in thousands USD).

    This tool is NOT strictly required to solve the target question but can help an
    exploration-based agent understand the available data. It may also act as a
    distractor because it exposes many items that are irrelevant to the final
    computation.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name, amount FROM allocation_items")
        return cur.fetchall()
    finally:
        conn.close()