import sqlite3
from functools import wraps

DB_PATH = "synthetic_finance.db"  # The database will be generated beforehand by synthetic_db_generator.py


def _with_connection(fn):
    """Decorator that opens/closes a read-only connection around a DB-accessing tool."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            result = fn(conn, *args, **kwargs)
        finally:
            conn.close()
        return result

    return wrapper


@_with_connection
def get_industrial_packaging_sales_2011(conn):
    """Return overall (global) Industrial Packaging sales in 2011, expressed in billions of USD (float)."""
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_billion
        FROM sales
        WHERE segment = 'Industrial Packaging'
          AND region   = 'Global'
          AND year     = 2011
        LIMIT 1;
        """
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in database")
    return float(row[0])


@_with_connection
def get_na_industrial_packaging_sales_2011(conn):
    """Return North-American Industrial Packaging sales in 2011, expressed in billions of USD (float)."""
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_billion
        FROM sales
        WHERE segment = 'Industrial Packaging'
          AND region   = 'North America'
          AND year     = 2011
        LIMIT 1;
        """
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in database")
    return float(row[0])


def compute_percentage(part: float, whole: float) -> int:
    """Utility tool: given part and whole, return rounded percentage as integer (e.g., 0-100)."""
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage")
    return int(round((part / whole) * 100))
