import os
import sqlite3
from typing import List, Tuple, Optional

"""
Augmented Finance QA – Tooling Layer
===================================
This module exposes a richer set of helper functions that sit on top of the
*augmented* SQLite database created by `synthetic_db_generator_augmented.py`.
The schema is intentionally more granular (events-driven) and noisier (multiple
plans, extra tables).  The tools below are therefore also more granular so that
an agent has to chain several of them together to reach the final result.

Available public functions (see individual doc-strings for details):

1. list_compensation_plans()          -> List[str]
2. get_opening_non_vested_balance()   -> int
3. get_yearly_event_total()           -> int
4. get_reserved_shares()              -> int
5. compute_percentage()               -> str

A *typical* reasoning chain for the target question might be:
    a) list_compensation_plans()        # decide which plan to analyse
    b) get_opening_non_vested_balance() # starting balance for 2006
    c) get_yearly_event_total()         # total of each event type in 2006
    d) algebra to derive closing balance 2006
    e) get_reserved_shares()            # denominator
    f) compute_percentage()             # format the final answer

NOTE: no function below exposes raw SQL to the agent.
"""

###############################################################################
# Internal helpers (not exported)
###############################################################################

_DB_ENV_VAR = "FINANCE_DB_PATH"
_DEFAULT_DB = "synthetic_finance.db"


def _db_path() -> str:
    """Return path to the SQLite database file (allows env override)."""
    return os.getenv(_DB_ENV_VAR, _DEFAULT_DB)


def _fetch_one(query: str, params: Tuple) -> Optional[Tuple]:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return tuple(row) if row else None


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return [tuple(r) for r in rows]

###############################################################################
# Public tools
###############################################################################

def list_compensation_plans() -> List[str]:
    """Return *all* compensation plan names tracked in the database."""
    rows = _fetch_all("SELECT name FROM plans ORDER BY name;", ())
    return [r[0] for r in rows]


def get_opening_non_vested_balance(plan_name: str, year: int) -> int:
    """Return the non-vested balance at the *end* of the previous year.

    For convenience we treat any equity event recorded on *YYYY-12-31* with
    `event_type = 'opening_balance'` as the starting balance for the following
    year.  If no explicit opening balance is found an exception is raised.
    """
    as_of_date = f"{year-1}-12-31"
    q = (
        """
        SELECT ee.shares
          FROM equity_events AS ee
          JOIN plans        AS p ON p.plan_id = ee.plan_id
         WHERE p.name = ?
           AND ee.event_type = 'opening_balance'
           AND ee.event_date = ?;
        """
    )
    row = _fetch_one(q, (plan_name, as_of_date))
    if row is None:
        raise ValueError(
            f"No opening balance recorded for plan '{plan_name}' on {as_of_date}."
        )
    return row[0]


def get_yearly_event_total(plan_name: str, year: int, event_type: str) -> int:
    """Return aggregated *shares* for a given event type in a calendar year.

    Parameters
    ----------
    plan_name : str
        Exact plan name.
    year : int
        Calendar year of interest.
    event_type : str
        One of 'grant', 'vest', 'forfeit', or any other code stored in the
        `equity_events` table.
    """
    if event_type not in {"grant", "vest", "forfeit", "purchase", "match", "opening_balance"}:
        raise ValueError("Unsupported event_type provided.")

    start = f"{year}-01-01"
    end = f"{year}-12-31"

    q = (
        """
        SELECT COALESCE(SUM(ee.shares), 0)
          FROM equity_events AS ee
          JOIN plans        AS p ON p.plan_id = ee.plan_id
         WHERE p.name = ?
           AND ee.event_type = ?
           AND ee.event_date BETWEEN ? AND ?;
        """
    )
    row = _fetch_one(q, (plan_name, event_type, start, end))
    return row[0] if row else 0


def get_reserved_shares(plan_name: str, as_of_date: str) -> int:
    """Return the *latest* reservation balance **on or before** `as_of_date`."""
    q = (
        """
        SELECT pr.shares_reserved
          FROM plan_reservations AS pr
          JOIN plans             AS p ON p.plan_id = pr.plan_id
         WHERE p.name = ?
           AND pr.reservation_date <= ?
      ORDER BY pr.reservation_date DESC
         LIMIT 1;
        """
    )
    row = _fetch_one(q, (plan_name, as_of_date))
    if row is None:
        raise ValueError(
            f"No reservation information for plan '{plan_name}' up to {as_of_date}."
        )
    return row[0]


def compute_percentage(part: int, whole: int, precision: int = 1) -> str:
    """Return `part / whole * 100` formatted as a percentage string."""
    if whole == 0:
        raise ValueError("Cannot compute percentage – denominator is zero.")
    pct = round((part / whole) * 100, precision)
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)


__all__ = [
    "list_compensation_plans",
    "get_opening_non_vested_balance",
    "get_yearly_event_total",
    "get_reserved_shares",
    "compute_percentage",
]