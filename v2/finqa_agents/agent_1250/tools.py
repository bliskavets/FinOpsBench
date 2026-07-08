import sqlite3
from typing import Tuple, Optional

_DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: Tuple = (), db_path: str = _DB_PATH) -> Optional[Tuple]:
    """Utility wrapper that executes a SQL query expecting a single row.

    Parameters
    ----------
    query : str
        The SQL query to run.
    params : Tuple
        Parameters for the SQL query.
    db_path : str
        Path to the SQLite database file.
    Returns
    -------
    Optional[Tuple]
        The first row of the result set or ``None`` if nothing found.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def get_amount_of_revenue_item(description: str) -> Tuple[float, str]:
    """Retrieve the numeric *amount* for a given revenue line item.

    This function looks up *description* inside the synthetic finance database
    and returns the recorded amount together with its *unit* ("million" or
    "billion"). The amount is always expressed in the original unit that
    appears in the disclosure.

    Example
    -------
    >>> get_amount_of_revenue_item("Tricare Administrative Services Fees")
    (50.1, "million")
    """
    row = _fetch_one(
        """
        SELECT amount, unit
        FROM revenue_breakdown
        WHERE description = ?
        """,
        (description,),
    )
    if row is None:
        raise ValueError(f"No revenue item found with description: {description!r}")
    amount, unit = row
    return float(amount), unit


def get_percentage_of_revenue_item(description: str) -> float:
    """Retrieve the *percentage of total premiums & ASO fees* represented by the item.

    The value is returned as a floating-point percentage, e.g. ``0.4`` for
    *0.4 %*.
    """
    row = _fetch_one(
        """
        SELECT percentage_of_total
        FROM revenue_breakdown
        WHERE description = ?
        """,
        (description,),
    )
    if row is None:
        raise ValueError(f"No revenue item found with description: {description!r}")
    (pct,) = row
    return float(pct)
