import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (kept private – *not* intended to be used by an agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple = ()) -> Union[int, float]:
    """Helper that executes a scalar SQL query and returns the first column."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the synthetic database.")
        return row[0]

# ---------------------------------------------------------------------------
# Public tools – these are the *only* functions the agent will see/use.
# ---------------------------------------------------------------------------

def get_ending_allowance_balance(year: int) -> float:
    """Return the *ending* allowance for doubtful accounts balance for a given fiscal year (in millions)."""
    query = "SELECT ending_balance FROM allowance_for_doubtful_accounts WHERE year = ?"
    return _fetch_single_value(query, (year,))


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Compute and return the percentage change from old_value to new_value.

    A positive result indicates an increase; a negative result indicates a decrease.
    """
    if old_value == 0:
        raise ValueError("Old value cannot be zero when calculating percentage change.")
    return ((new_value - old_value) / old_value) * 100


def format_percentage(value: float) -> str:
    """Format a numeric percentage to the nearest whole percent with a sign and a '%' symbol."""
    rounded = round(value)
    sign = "" if rounded < 0 else "+" if rounded > 0 else ""
    return f"{sign}{rounded}%"