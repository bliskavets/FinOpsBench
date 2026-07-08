import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _get_connection(db_path: Optional[str] = None):
    """Helper: return sqlite3 connection to the synthetic DB (read-only)."""
    path = db_path or DB_PATH
    # Using uri mode with immutable=1 prevents accidental writes.
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def fetch_metric_value(metric_name: str, year: int, db_path: Optional[str] = None) -> float:
    """
   Return the numeric value for a specific metric and year from the repurchase
    reserve activity table.

    Parameters
    ----------
    metric_name : str
        The row label of the metric (e.g., "change in estimate", "utilizations").
        Matching is case-insensitive and ignores leading/trailing whitespace.
    year : int
        The year (e.g., 2009, 2008) for which the value is requested.
    db_path : str, optional
        Path to the SQLite database. Defaults to the standard synthetic DB.

    Returns
    -------
    float
        The stored value.
    """
    metric_name = metric_name.strip().lower()
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM repurchase_reserve_activity
            WHERE metric = ? AND year = ?
            """,
            (metric_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No entry found for metric '{metric_name}' and year {year}.")
        return float(row[0])


def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """
    Compute the ratio of two numbers rounded to a specified precision.

    This generic math helper intentionally avoids hard-coding any domain
    knowledge so that agents must combine it with data-access tools.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; ratio undefined.")
    return round(numerator / denominator, precision)
