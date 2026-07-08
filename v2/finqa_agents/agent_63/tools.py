import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_single_value(category: str, year: int) -> float:
    """Internal helper to pull a single amount from the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM expenses
        WHERE category = ? AND year = ?
        """,
        (category, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No value found for category '{category}' and year {year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Public tools for the agent
# ---------------------------------------------------------------------------

def get_expense_amount(category: str, year: int) -> float:
    """Return the expense amount (in millions) for the given category and year."""
    return _fetch_single_value(category, year)

def compute_percent_change(old_value: float, new_value: float) -> float:
    """Compute the percent change from new_value to old_value (positive means an increase)."""
    change = old_value - new_value
    return (change / new_value) * 100.0
