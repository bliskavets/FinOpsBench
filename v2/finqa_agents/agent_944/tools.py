import sqlite3
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to obtain a SQLite connection (read-only)."""
    path = db_path or _DB_PATH
    return sqlite3.connect(path)


# ============================
# Public tools for the agents
# ============================

def list_rms_financial_years() -> List[int]:
    """Return a list of all years for which RMS financial figures are stored.

    Example:
        >>> list_rms_financial_years()
        [2014, 2015, 2016]
    """
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT year FROM rms_financials ORDER BY year ASC")
        rows = cursor.fetchall()
    return [row[0] for row in rows]


def get_rms_net_sales(year: int) -> int:
    """Return RMS net sales (in millions of USD) for a given year.

    Args:
        year: Four-digit calendar year (e.g., 2015).

    Returns:
        Net sales for the requested year, in millions of USD.
        Raises ValueError if the year is not found.
    """
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT net_sales_millions FROM rms_financials WHERE year = ?", (year,)
        )
        row = cursor.fetchone()
    if row is None:
        raise ValueError(f"No net sales data available for year {year}.")
    return row[0]
