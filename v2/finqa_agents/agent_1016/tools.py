import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # The DB is created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper for internal use
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Union[float, int, None]:
    """Utility to fetch a single value from the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_rd_expense_years() -> List[int]:
    """Return a list of all years for which R&D expense data exists in the database, sorted ascending."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM rd_expenses ORDER BY year ASC;")
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_rd_expense(year: int) -> float:
    """Return the R&D expense for the given year in millions of dollars.

    Parameters
    ----------
    year : int
        The fiscal year whose expense amount is requested.
    """
    amount = _fetch_one("SELECT amount_million FROM rd_expenses WHERE year = ?;", (year,))
    if amount is None:
        raise ValueError(f"No R&D expense data for year {year}.")
    return float(amount)


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from old_value to new_value.

    The value is positive for an increase and negative for a decrease.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero, cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with the requested number of decimals.

    For example, -1.0 becomes "-1.0%".
    """
    rounded = round(value, decimals)
    return f"{rounded:.{decimals}f}%"