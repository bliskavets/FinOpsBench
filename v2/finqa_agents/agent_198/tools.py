import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"


def _execute_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to execute a read-only query against the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_available_metrics() -> List[str]:
    """Return a list with the distinct metric names stored in the database.

    Example usage:
        >>> list_available_metrics()
        ['total net of cash collateral', 'liquid securities and other cash collateral …']
    """
    rows = _execute_query("SELECT DISTINCT metric FROM derivative_receivables ORDER BY metric;")
    return [r[0] for r in rows]


def get_metric_amount_for_year(metric: str, year: int) -> Union[int, None]:
    """Return the amount (in millions of dollars) for a given metric and year.

    Parameters
    ----------
    metric : str
        The metric name exactly as stored in the database.  Helpful values can
        be discovered via `list_available_metrics()`.
    year : int
        Four-digit year (e.g. 2018).

    Returns
    -------
    int or None
        The amount in millions if found; otherwise None.
    """
    rows = _execute_query(
        """
        SELECT amount_mn
        FROM derivative_receivables
        WHERE metric = ? AND year = ?
        LIMIT 1;
        """,
        (metric, year),
    )
    if rows:
        return rows[0][0]
    return None