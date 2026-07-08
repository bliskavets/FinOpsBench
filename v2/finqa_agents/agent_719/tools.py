import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Internal helper that returns a *new* SQLite connection to the synthetic DB."""
    return sqlite3.connect(DB_PATH)


def list_metric_ids(metric_name: str, start_year: int, end_year: int) -> List[int]:
    """
    Return a list of row-ids from the `metrics` table for the specified metric name and
    inclusive year range.

    Parameters
    ----------
    metric_name : str
        The name of the metric to filter on, e.g. "dividend_yield".
    start_year : int
        The first year in the range (inclusive).
    end_year : int
        The last year in the range (inclusive).

    Returns
    -------
    List[int]
        A list of primary-key IDs that match the criteria. The list is *not* guaranteed
        to be ordered.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id
        FROM   metrics
        WHERE  metric_name = ?
          AND  year BETWEEN ? AND ?;
        """,
        (metric_name, start_year, end_year),
    )
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_metric_value_by_id(metric_id: int) -> float:
    """
    Retrieve the numeric value of a metric row given its primary-key ID.

    Parameters
    ----------
    metric_id : int
        The primary key of the desired row in the `metrics` table.

    Returns
    -------
    float
        The value stored in the `value` column for that row.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT value FROM metrics WHERE id = ?;", (metric_id,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No metric found with id={metric_id}")
    return float(row[0])
