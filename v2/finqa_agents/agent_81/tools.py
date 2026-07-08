import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default path; can be overridden for tests


def _get_connection(db_path: Optional[str] = None):
    """Return a sqlite3 connection to the synthetic finance DB (read-only)."""
    path = db_path or _DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Valuation-allowance related tools
# ---------------------------------------------------------------------------

def get_valuation_allowance_balance(date: str, db_path: Optional[str] = None) -> int:
    """Return the valuation-allowance balance (integer) as of a specific ISO date (YYYY-MM-DD).

    Example usage:
        >>> get_valuation_allowance_balance("2010-01-01")
        25621
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.execute(
            "SELECT balance FROM valuation_allowance WHERE date = ?",
            (date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No valuation-allowance balance recorded for date {date}")
        return int(row["balance"])
    finally:
        conn.close()


def calculate_percentage_change(start_value: int, end_value: int) -> float:
    """Calculate percentage change from start_value to end_value.

    A decrease will result in a negative percentage.
    """
    if start_value == 0:
        raise ZeroDivisionError("Start value for percentage change cannot be zero.")
    return (end_value - start_value) / start_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Return the percentage as a string rounded to the given decimals and suffixed with '%'.

    Negative values keep the minus sign; positive values are *not* prefixed with '+'.
    """
    rounded = round(value, decimals)
    return f"{rounded}%"