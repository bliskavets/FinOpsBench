import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default location used by the evaluation harness


def _run_query(query: str, params: tuple = ()):  # Internal helper – NOT intended to be used as a tool
    """Safely execute a read-only query against the synthetic finance database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools (exposed to the agent)
# ---------------------------------------------------------------------------

def get_rent_expense_for_year(year: int) -> int:
    """Return the company’s rent expense under operating leases for the given fiscal year (in millions USD).

    Example usage:
        >>> get_rent_expense_for_year(2012)
        488
    """
    rows = _run_query("SELECT amount_million FROM rent_expense WHERE year = ?", (year,))
    if not rows:
        raise ValueError(f"No rent-expense data found for year {year}.")
    return rows[0][0]


def list_years_with_rent_data() -> List[int]:
    """Return a list of fiscal years for which rent-expense information is available in the database."""
    rows = _run_query("SELECT year FROM rent_expense ORDER BY year")
    return [r[0] for r in rows]


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Compute percentage change from old_value to new_value.

    The result is returned as a floating-point number (not rounded). Positive values
    indicate an increase, negative values a decrease.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value must be non-zero to compute percentage change.")
    return (new_value - old_value) / old_value * 100