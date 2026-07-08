import os
import sqlite3
from typing import List, Tuple, Optional

"""
Finance QA – Helper Tools
------------------------
These tools are thin, human–readable abstractions on top of the SQLite
knowledge-base created by `synthetic_db_generator.py`.  They purposely
hide the underlying SQL details from the agent and expose only the
information that is potentially helpful for solving the task.

NOTE:
    * Every function establishes its own read-only connection to the
      database file whose location is determined at runtime.  By
      default we look for a file called ``synthetic_finance.db`` in the
      current working directory, but the user may override this by
      setting the environment variable ``FINANCE_DB_PATH``.
    * No function exposes raw SQL access – the agent must compose higher
      level calls to obtain the required facts.
"""

###############################################################################
# Internal helpers – not exposed to the agent
###############################################################################

def _get_db_path() -> str:
    """Return the path to the SQLite database file."""
    return os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Utility for running a SELECT that is expected to return *one* row."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return tuple(row) if row else None


###############################################################################
# Public tools – exposed to the agent
###############################################################################

def list_available_plans() -> List[str]:
    """Return the names of all equity-based compensation plans we track."""
    rows = _fetch_one("SELECT GROUP_CONCAT(name, '||') FROM plans", ())
    if rows is None:
        return []
    # rows[0] is a single string with delimiter '||'
    return rows[0].split("||") if rows[0] else []


def get_non_vested_balance(plan_name: str, as_of_date: str) -> int:
    """Return the *non-vested* restricted stock balance for the given plan.

    Parameters
    ----------
    plan_name : str
        The exact name of the plan as returned by ``list_available_plans``.
    as_of_date : str (YYYY-MM-DD)
        The date for which the balance is requested. The tool will find the
        latest *non-vested* movement that is **on or before** this date.
    """
    query = (
        """
        SELECT rsm.shares
          FROM restricted_stock_movements AS rsm
          JOIN plans               AS p  ON p.plan_id = rsm.plan_id
         WHERE p.name = ?
           AND rsm.movement_type = 'non-vested'
           AND rsm.movement_date <= ?
      ORDER BY rsm.movement_date DESC
         LIMIT 1;
        """
    )
    row = _fetch_one(query, (plan_name, as_of_date))
    if row is None:
        raise ValueError(
            f"No non-vested balance found for plan '{plan_name}' up to {as_of_date}."
        )
    return row[0]


def get_reserved_shares(plan_name: str, as_of_date: str) -> int:
    """Return the number of shares reserved for future issuance for a plan.

    Similar semantics to ``get_non_vested_balance`` – we pick the latest entry
    **on or before** the supplied date.
    """
    query = (
        """
        SELECT pr.shares_reserved
          FROM plan_reservations AS pr
          JOIN plans            AS p  ON p.plan_id = pr.plan_id
         WHERE p.name = ?
           AND pr.reservation_date <= ?
      ORDER BY pr.reservation_date DESC
         LIMIT 1;
        """
    )
    row = _fetch_one(query, (plan_name, as_of_date))
    if row is None:
        raise ValueError(
            f"No reservation data found for plan '{plan_name}' up to {as_of_date}."
        )
    return row[0]


def compute_percentage(part: int, whole: int, precision: int = 1) -> str:
    """Return `part / whole * 100` formatted as a percentage string.

    The result is rounded to the specified number of decimal places.
    Example: ``compute_percentage(5, 200, 1) -> '2.5%'``
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage – divisor is zero.")
    pct = round((part / whole) * 100, precision)
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)


__all__ = [
    "list_available_plans",
    "get_non_vested_balance",
    "get_reserved_shares",
    "compute_percentage",
]