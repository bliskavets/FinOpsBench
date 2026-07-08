import sqlite3
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"  # default location used by generator


@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached SQLite connection to the synthetic finance db."""
    return sqlite3.connect(DB_PATH)


def list_years_for_metric(metric_name: str) -> List[int]:
    """
    Given a metric name (for example "interest income"), return **all** fiscal
    years (as integers) for which the database contains a value for that metric.

    The years are returned in ascending order.
    """
    conn = _get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT ym.fiscal_year
        FROM yearly_metrics AS ym
        JOIN metrics AS m ON m.id = ym.metric_id
        WHERE m.metric_name = ?
        ORDER BY ym.fiscal_year ASC;
        """,
        (metric_name,),
    )
    rows = cur.fetchall()
    return [row[0] for row in rows]


def get_metric_amount(metric_name: str, fiscal_year: int) -> int:
    """
    Return the amount (in millions) stored in the database for the given
    `metric_name` and `fiscal_year`.

    Example usage:
        >>> get_metric_amount("interest income", 2007)
        647
    """
    conn = _get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT ym.amount_millions
        FROM yearly_metrics AS ym
        JOIN metrics AS m ON m.id = ym.metric_id
        WHERE m.metric_name = ? AND ym.fiscal_year = ?;
        """,
        (metric_name, fiscal_year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No value found for metric '{metric_name}' in fiscal year {fiscal_year}."
        )
    return row[0]
