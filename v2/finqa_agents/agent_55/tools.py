import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

def _ensure_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {DB_PATH}. Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)


def get_cumulative_return(entity: str, as_of_date: str) -> float:
    """
    Retrieve the cumulative total return (indexed to 100) for the given *entity* at the
    specified *as_of_date* (format: YYYY-MM-DD).
    Example usage:
        >>> get_cumulative_return("a o smith corp", "2007-12-31")
        142.72
    """
    conn = _ensure_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cum_return
        FROM cumulative_returns
        WHERE lower(entity) = lower(?) AND report_date = ?
        """,
        (entity, as_of_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No cumulative return record for entity '{entity}' on date '{as_of_date}'."
        )
    return float(row[0])


def calculate_difference(value_1: float, value_2: float) -> float:
    """
    Compute the difference between two numeric values (value_1 - value_2) and round to
    two decimal places.
    The tool purposefully separates numeric computation from data retrieval so an agent
    has to chain multiple calls.
    """
    return round(value_1 - value_2, 2)


def format_percentage(diff: float) -> str:
    """
    Format a numeric *diff* as a signed percentage string with two-decimal precision.
    Example:
        >>> format_percentage(-67.67)
        '-67.67%'
    """
    sign_fmt = "+.2f" if diff < 0 else ".2f"
    # We keep the minus sign automatically for negative numbers; add plus sign for none.
    if diff < 0:
        return f"{diff:.2f}%"
    else:
        return f"{diff:.2f}%"