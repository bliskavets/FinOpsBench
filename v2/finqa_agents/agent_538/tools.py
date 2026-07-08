import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection():
    """Internal helper to create a read-only connection to the SQLite DB."""
    # URI mode with immutable=1 guards against writes from the tool layer
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def list_available_report_dates(company: str) -> List[str]:
    """
    Return all report dates (as strings) for which stock performance entries exist
    for the given company, ordered chronologically.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT report_date
            FROM stock_performance
            WHERE company = ?
            ORDER BY report_date
            """,
            (company.upper(),),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_stock_value(company: str, report_date: str) -> float:
    """
    Return the stock performance value for `company` at the specified `report_date`.
    The report_date should be in the format ``MM/DD/YYYY`` as stored in the DB.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM stock_performance
            WHERE company = ? AND report_date = ?
            """,
            (company.upper(), report_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No stock performance entry found for {company} on {report_date}."
            )
    return row[0]


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def calculate_percentage_change(start_value: float, end_value: float) -> float:
    """
    Calculate the percentage change from `start_value` to `end_value`.
    A negative number indicates a decline.
    Example: (128, 162) -> -21.0
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must not be zero when computing percentage change")
    return ((end_value - start_value) / start_value) * 100


__all__ = [
    "list_available_report_dates",
    "get_stock_value",
    "calculate_percentage_change",
]