import os
import sqlite3
from functools import lru_cache

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached connection to the local SQLite database."""
    if not os.path.isfile(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. "
            "Make sure synthetic_db_generator.py has been executed first."
        )
    # Using `check_same_thread=False` to make the connection usable from any thread
    return sqlite3.connect(_DB_PATH, check_same_thread=False)

# ---------------------------------------------------------------------------
# Exposed TOOL FUNCTIONS
# ---------------------------------------------------------------------------

def get_level3_asset_balance(year: int) -> float:
    """Retrieve Devon's level-3 plan asset balance (in USD millions) at year-end.

    Parameters
    ----------
    year : int
        Calendar year whose closing balance is requested.

    Returns
    -------
    float
        Balance in millions of USD for the specified year.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT balance_millions FROM level3_plan_assets WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No level-3 plan asset data available for year {year}.")
    return float(row[0])

def calculate_percentage_change(start_value: float, end_value: float, precision: int = 1) -> float:
    """Compute percentage change from start_value to end_value.

    The result is rounded to the specified number of decimal places (default 1).
    """
    if start_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a zero starting value.")
    change = (end_value - start_value) / start_value * 100
    return round(change, precision)

def format_percentage(value: float) -> str:
    """Format a numeric percentage with a trailing percent sign (e.g., 13.7)."""
    return f"{value}%"