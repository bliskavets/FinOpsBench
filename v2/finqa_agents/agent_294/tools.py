import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path created by synthetic_db_generator.py


def _fetch_inventory_balance(fiscal_year: int, valuation_method: str) -> Optional[int]:
    """Internal helper to fetch the inventory balance (net, in thousands of USD)
    for the given fiscal year and valuation method. Returns None if not found.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_net_thousands
            FROM inventory_balances
            WHERE fiscal_year = ? AND UPPER(valuation_method) = UPPER(?)
            LIMIT 1;
            """,
            (fiscal_year, valuation_method),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# --------------------------- PUBLIC TOOLS ------------------------------------

def get_inventory_balance(fiscal_year: int, valuation_method: str) -> int:
    """Return the net inventory balance (in thousands of USD) for the specified
    fiscal year and valuation method (e.g., "LIFO" or "FIFO").

    Example:
        >>> get_inventory_balance(2016, "LIFO")
        4325868
    """
    balance = _fetch_inventory_balance(fiscal_year, valuation_method)
    if balance is None:
        raise ValueError(
            f"No inventory data found for fiscal year {fiscal_year} under {valuation_method}."
        )
    return balance


def calculate_inventory_change(start_year: int, end_year: int, valuation_method: str) -> int:
    """Calculate the change (end minus start) in inventory balances, in thousands
    of USD, for the specified valuation method between two fiscal years.

    Positive result = increase in inventory. Negative = decrease.
    """
    start_bal = get_inventory_balance(start_year, valuation_method)
    end_bal = get_inventory_balance(end_year, valuation_method)
    return end_bal - start_bal


def cfo_effect_from_inventory_change(change_in_inventory: int) -> int:
    """Given a change in inventory (thousands of USD), compute the impact on
    Cash Flow from Operations (CFO) following working-capital logic.

    An increase in inventory (positive change) is a *use* of cash and therefore
    reduces CFO by the same amount. Conversely, a decrease releases cash and
    increases CFO.
    """
    return -change_in_inventory
