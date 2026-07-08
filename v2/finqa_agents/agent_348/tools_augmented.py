"""tools_augmented.py

High-level, human-readable helper functions that act as *tools* for an
agent.  The functions expose just enough of the underlying (augmented)
SQLite schema so that an agent can, through a sequence of calls, obtain
values required to solve tasks.  Direct ad-hoc SQL access is deliberately
NOT provided – the agent must compose the provided abstractions.

All monetary amounts are expressed in *millions of USD* as they are
stored in the database.
"""

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not intended as standalone tools)
# ---------------------------------------------------------------------------

def _get_conn(db_path: Optional[str] = None):
    """Return a read-only SQLite connection (caller must close)."""
    path = db_path or DB_PATH
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# Exposed TOOL FUNCTIONS
# ---------------------------------------------------------------------------

def list_statement_ids(year: int, statement_type: str = "income", db_path: Optional[str] = None) -> List[int]:
    """Return *all* statement_id values for the given year & type.

    Parameters
    ----------
    year : int
        The fiscal year of interest, e.g. ``2011``.
    statement_type : str, default "income"
        One of the standard statement categories such as ``income``,
        ``balance`` or ``cash_flow``.

    Returns
    -------
    List[int]
        A possibly empty list of integer IDs that reference rows in the
        ``financial_statements`` table.
    """
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT statement_id
        FROM financial_statements
        WHERE year = ? AND statement_type = ?
        ORDER BY statement_id
        """,
        (year, statement_type),
    )
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids


def list_available_metrics(db_path: Optional[str] = None) -> List[str]:
    """Return the names of *all* metrics stored in the DB (noise included)."""
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_metric_id(metric_name: str, db_path: Optional[str] = None) -> int:
    """Translate a human-readable *metric name* to its internal ID.

    The function raises ``ValueError`` if the metric cannot be found.
    """
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT metric_id FROM metrics WHERE name = ?", (metric_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(row[0])


def get_metric_amount(statement_id: int, metric_id: int, db_path: Optional[str] = None) -> float:
    """Return the *amount* for the given (statement_id, metric_id) pair.

    The value represents *millions of USD*.
    """
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM statement_metrics
        WHERE statement_id = ? AND metric_id = ?
        """,
        (statement_id, metric_id),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No metric amount found for statement_id={statement_id} & metric_id={metric_id}."
        )
    return float(row[0])


def list_years_with_statement_type(statement_type: str = "income", db_path: Optional[str] = None) -> List[int]:
    """Return years for which a particular *statement_type* exists (mostly noise)."""
    conn = _get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT year
        FROM financial_statements
        WHERE statement_type = ?
        ORDER BY year
        """,
        (statement_type,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def calculate_absolute_percentage_change(start_amount: float, end_amount: float) -> float:
    """Compute the *absolute* percentage change from *start_amount* to *end_amount*.

    The return value is a floating-point number; e.g. a result of ``15.1``
    corresponds to *15.1 %*.
    """
    if start_amount == 0:
        raise ZeroDivisionError("Start amount cannot be zero when computing percentage change.")
    return abs(end_amount - start_amount) / start_amount * 100
