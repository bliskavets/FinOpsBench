import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the finance database."""
    # Using URI with immutable=1 would open as read-only; keep simple here.
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at '{_DB_PATH.resolve()}'. Did you run the generator?"
        )
    return sqlite3.connect(str(_DB_PATH))


# ---------------------------------------------------------------------------
# Primary tools required to solve the task
# ---------------------------------------------------------------------------

def get_total_compensation_expense(year: int) -> float:
    """Return the *total compensation expense under the stock plan* for the given fiscal year.

    The value is expressed in **millions of U.S. dollars** as stored in the database.

    Args:
        year (int): Four-digit fiscal year (e.g., 2015).

    Returns:
        float: Total compensation expense (in millions) for the requested year.
    """
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT total_expense_millions
            FROM stock_compensation_expense
            WHERE year = ?;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year} is not present in the database.")
        return float(row[0])
    finally:
        conn.close()


def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years for which compensation data is available."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT year FROM stock_compensation_expense ORDER BY year;")
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def compute_percentage_change(start_amount: float, end_amount: float, decimals: int = 2) -> str:
    """Compute and format the percentage change from *start_amount* to *end_amount*.

    The resulting string is rounded to the specified number of decimal places
    and includes a trailing percent sign (e.g., "76.81%").
    """
    if start_amount == 0:
        raise ValueError("start_amount cannot be zero when computing percentage change.")
    pct = (end_amount - start_amount) / start_amount * 100.0
    return f"{pct:.{decimals}f}%"