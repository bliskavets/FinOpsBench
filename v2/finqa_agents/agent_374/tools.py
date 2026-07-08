import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# By default the database will be generated at this relative path.  The tools
# assume the generator has already been executed before they are invoked.
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# Internal helper to read from SQLite (kept private – not exposed as a tool).

def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Execute `query` with `params` and return the first row."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic database not found at '{_DB_PATH}'. Run the generator first."
        )
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    if row is None:
        raise ValueError("No data found for given parameters.")
    return row

# ---------------------------------------------------------------------------
# Exposed Tools (agent-callable functions)
# ---------------------------------------------------------------------------

def get_dividend_amount_for_year(year: int) -> float:
    """Return the cash dividend amount (in millions of USD) that
    the company received in the given `year`.
    Example usage:
        amount_2010 = get_dividend_amount_for_year(2010)
    """
    (amount,) = _fetch_one(
        "SELECT amount_million FROM dividends WHERE year = ?", (year,)
    )
    return float(amount)


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage growth from `old_value` → `new_value`.
    The result is expressed as a positive/negative float percentage.
    Example: old_value=56, new_value=71  ->  26.785714285714285
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute growth rate")
    return (new_value - old_value) / old_value * 100.0


def list_available_dividend_years() -> List[int]:
    """Return a list of years for which dividend information is available.
    This supplementary tool can help to explore the data set and is *not*
    strictly necessary to answer the target question.
    """
    if not os.path.exists(_DB_PATH):
        return []
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute("SELECT year FROM dividends ORDER BY year")
        years = [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()
    return years
