import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection(db_path: str = DB_PATH):
    """Helper to create a read-only sqlite connection."""
    # sqlite does not support explicit read-only flag in python stdlib, but we keep access minimal
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_metric_value_for_year(year: int, metric: str, db_path: str = DB_PATH) -> Optional[float]:
    """
    Retrieve the numeric value of a given financial metric for a specific year.

    Parameters
    ----------
    year : int
        The year for which the metric value is requested (e.g. 2007).
    metric : str
        The metric identifier stored in the database, e.g. "total_intangibles_2014_net".
    db_path : str, optional
        Path to the sqlite database file. Defaults to the synthetic finance DB generated earlier.

    Returns
    -------
    Optional[float]
        The metric value if found, otherwise None.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM financial_metrics
            WHERE year = ? AND metric = ?
            """,
            (year, metric,),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def compute_percent_change(old_value: float, new_value: float) -> float:
    """
    Compute the percent change from old_value to new_value.

    Parameters
    ----------
    old_value : float
        The starting value.
    new_value : float
        The ending value.

    Returns
    -------
    float
        The percentage change expressed as a number (e.g. 65 for 65% increase, -10 for 10% decrease).
    """
    if old_value == 0:
        raise ValueError("Cannot compute percent change when old_value is zero.")
    return (new_value - old_value) / old_value * 100.0
