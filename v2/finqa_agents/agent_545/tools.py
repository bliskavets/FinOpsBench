import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default location for the generated database

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed as a tool). All public tool functions live
# underneath and call this helper so the agent never deals with raw SQL.
# ---------------------------------------------------------------------------

def _fetch_inventory_balance(year: int, valuation_type: str) -> int:
    """Internal helper to obtain a single inventory balance from the DB."""
    valuation_type = valuation_type.lower().strip()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount FROM inventory_balances
        WHERE year = ? AND LOWER(valuation_type) = ?
        LIMIT 1;
        """,
        (year, valuation_type),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No inventory data for year={year}, valuation_type={valuation_type}")
    return int(row[0])

# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def get_fifo_inventory(year: int) -> int:
    """Return the merchandise inventory balance valued at FIFO (net) for a given fiscal year."""
    return _fetch_inventory_balance(year, "fifo_net")


def get_lifo_inventory(year: int) -> int:
    """Return the merchandise inventory balance valued at LIFO (net) for the specified fiscal year."""
    return _fetch_inventory_balance(year, "lifo_net")


def get_inventory_balance(year: int, valuation_type: str) -> int:
    """Generic accessor for any inventory balance.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2013)
    valuation_type : str
        One of: "fifo_net", "lifo_net", "lifo_adjustments" (case-insensitive)
    """
    return _fetch_inventory_balance(year, valuation_type)


def compute_percentage_change(original_value: Union[int, float], new_value: Union[int, float]) -> float:
    """Compute the percentage change from *original_value* to *new_value*.

    Returned value is a float representing the percentage increase (positive)
    or decrease (negative).  For example, compute_percentage_change(100, 110)
    returns 10.0  (meaning a 10% increase).
    """
    if original_value == 0:
        raise ValueError("Original value is zero; cannot compute percentage change.")
    return (new_value - original_value) / original_value * 100
