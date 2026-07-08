import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# TOOLING LAYER  (basic version)
# ---------------------------------------------------------------------------
# Each function below is a *tool* that an agent can call.  Tools hide the
# raw SQL behind a clean, human-readable interface.  The only financial data
# stored in the current database concerns historical rent-expense figures.
# ---------------------------------------------------------------------------


def get_rent_expense(year: int) -> float:
    """Return Visa Inc.'s total rent expense (in millions of USD) for *year*.

    Parameters
    ----------
    year : int
        Fiscal year to query (e.g., 2012).

    Returns
    -------
    float
        Rent expense expressed in *millions* of U.S. dollars.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT amount_million FROM rent_expenses WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No rent-expense figure found for year {year}.")
    return float(row[0])


def list_available_rent_years() -> List[int]:
    """Return a sorted list of fiscal years for which rent-expense data exist."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM rent_expenses ORDER BY year;")
    years = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return years


def calculate_percent_increase(old_value: float, new_value: float) -> float:
    """Compute percentage increase from *old_value* to *new_value*.

    The return value is the raw percentage (e.g., 5.6 for a 5.6 % increase).
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero base value.")
    return (new_value - old_value) / old_value * 100.0


__all__ = [
    "get_rent_expense",
    "list_available_rent_years",
    "calculate_percent_increase",
]