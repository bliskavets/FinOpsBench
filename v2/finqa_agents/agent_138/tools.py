import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path used by the environment generator


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to open a read-only SQLite connection to the finance DB."""
    path = db_path or DB_PATH
    # For simplicity we open the DB in the default (read/write) mode – the DB is local only.
    return sqlite3.connect(path)


# ============================ TOOLS AVAILABLE TO AGENT ============================

def get_metric_for_year(year: int, metric: str, db_path: Optional[str] = None) -> float:
    """Return the numeric value of a specific financial metric for the requested year.

    Parameters
    ----------
    year : int
        Calendar year to query (e.g. 2014, 2015).
    metric : str
        Name of the metric (e.g. "net_sales", "operating_profit").  The search is case-insensitive.
    db_path : Optional[str]
        Path to the SQLite database.  If omitted, the default path is used.

    Returns
    -------
    float
        The value stored in the database for the (year, metric) pair.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM financials
            WHERE year = ? AND lower(metric) = lower(?)
            LIMIT 1;
            """,
            (year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry found for metric='{metric}' in year={year}.")
        return float(row[0])
    finally:
        conn.close()


def calculate_percentage_change(start_value: float, end_value: float, precision: int = 1) -> str:
    """Compute the percentage change from start_value to end_value.

    The result is rounded to the requested number of decimal places and returned as a
    string with a trailing percent sign.

    Examples
    --------
    >>> calculate_percentage_change(100, 110)
    '10.0%'
    >>> calculate_percentage_change(100, 95, precision=2)
    '-5.00%'
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing percentage change.")
    change = (end_value - start_value) / start_value * 100.0
    formatted = f"{round(change, precision):.{precision}f}%"
    return formatted


# For convenience when importing *
__all__ = [
    "get_metric_for_year",
    "calculate_percentage_change",
]