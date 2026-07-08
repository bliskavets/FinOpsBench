import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to open a read-only connection to the SQLite DB."""
    path = db_path or _DB_PATH
    return sqlite3.connect(path)


def get_exit_cost_liability_balance(report_date: str, db_path: Optional[str] = None) -> int:
    """Return the liability balance (in millions USD) reported on a specific date.

    Parameters
    ----------
    report_date : str
        The reporting date in ISO format (YYYY-MM-DD).
    db_path : str, optional
        Custom path to the SQLite database. Defaults to 'synthetic_finance.db'.

    Returns
    -------
    int
        The liability balance for the given report date.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT liability_balance
        FROM exit_cost_liabilities
        WHERE report_date = ?
        LIMIT 1
        """,
        (report_date,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No liability balance found for date {report_date}")
    return int(row[0])


def compute_absolute_difference(value_a: int, value_b: int) -> int:
    """Compute the absolute difference between two numeric values."""
    return abs(value_a - value_b)


# A list of tool callables that an agent-framework can iterate over automatically
# (Useful for auto-exposing tools in some agent libraries.)
TOOLS = [
    get_exit_cost_liability_balance,
    compute_absolute_difference,
]