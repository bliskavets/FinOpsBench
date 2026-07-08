import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location set by the synthetic_db_generator


def _query_single_value(query: str, params: tuple) -> float:
    """Internal helper to run a SELECT that returns a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        result = cur.fetchone()
        if result is None:
            raise ValueError("No data found for the given parameters.")
        return float(result[0])
    finally:
        conn.close()


def get_amount_by_category(category: str) -> float:
    """
    Retrieve the monetary amount (in thousands of USD) that corresponds to an allocation
    line-item category from the purchase-price allocation table.

    Parameters
    ----------
    category : str
        The exact category name, e.g. "cash" or
        "other assets including investment in tradehelm".

    Returns
    -------
    float
        The numeric amount associated with that category.  Negative
        numbers represent deductions in the allocation schedule.
    """
    query = """
        SELECT amount
        FROM purchase_price_allocation
        WHERE category = ?
    """
    return _query_single_value(query, (category,))


def list_allocation_categories() -> List[str]:
    """
    Return a list with the names of all categories present in the
    purchase_price_allocation table.  This can be useful for exploration
    or sanity-checking before requesting individual amounts.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT category FROM purchase_price_allocation")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()