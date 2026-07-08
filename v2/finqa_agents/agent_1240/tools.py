import sqlite3
from functools import wraps

DB_PATH = "synthetic_finance.db"


def _with_connection(fn):
    """Decorator that opens/closes a sqlite connection around the call."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            return fn(conn, *args, **kwargs)
        finally:
            conn.close()

    return wrapper


# ---------------------------------------------------------------------------
# Core finance-related helpers (these are enough to solve the task)
# ---------------------------------------------------------------------------

@_with_connection
def fetch_acquisition_item_amount(conn: sqlite3.Connection, item_name: str) -> float:
    """Return the dollar amount (in millions) of a specific acquisition line-item.

    Example: fetch_acquisition_item_amount("goodwill") -> 61.0
    """
    cur = conn.execute(
        """
        SELECT amount_millions
        FROM acquisition_items
        WHERE lower(item_name) = lower(?)
        """,
        (item_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Item '{item_name}' not found in acquisition_items table")
    return float(row[0])


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Return numerator/denominator * 100 rounded to the specified decimals."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero to compute percentage")
    return round(numerator / denominator * 100, decimals)


def format_percentage(value: float) -> str:
    """Convert a numeric percentage value to a human-readable string with a % sign."""
    return f"{value}%"


# ---------------------------------------------------------------------------
# Supplementary / distraction helpers (not strictly needed but available)
# ---------------------------------------------------------------------------

@_with_connection
def list_all_acquisition_items(conn: sqlite3.Connection):
    """Return a list of tuples (item_name, amount) for the entire Implex acquisition."""
    cur = conn.execute(
        "SELECT item_name, amount_millions FROM acquisition_items ORDER BY item_name"
    )
    return cur.fetchall()


@_with_connection
def acquisition_item_exists(conn: sqlite3.Connection, item_name: str) -> bool:
    """Check if a given line-item exists in the database (case-insensitive)."""
    cur = conn.execute(
        "SELECT 1 FROM acquisition_items WHERE lower(item_name) = lower(?) LIMIT 1",
        (item_name,),
    )
    return cur.fetchone() is not None


__all__ = [
    "fetch_acquisition_item_amount",
    "calculate_percentage",
    "format_percentage",
    "list_all_acquisition_items",
    "acquisition_item_exists",
]