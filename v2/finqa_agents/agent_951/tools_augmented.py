import sqlite3
from typing import List, Tuple, Optional

"""
Tools – Augmented Layer
=======================
These utilities sit on top of *synthetic_finance.db* produced by
``synthetic_db_generator_augmented.py``.  They purposefully expose the data
through a few different abstractions so that the agent must perform at least
*two* tool invocations (ideally three) in order to derive the final answer.

A handful of extra / distractor helpers are also exported.  They return correct
information but are **not** required for the canonical solution – their sole
purpose is to increase the branching factor of possible reasoning paths.
"""

DB_PATH = "synthetic_finance.db"  # default location – can be overridden via kwargs

# ---------------------------------------------------------------------------
# Internal DB helpers (not meant to be used by an agent directly)
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[str] = None):
    return sqlite3.connect(db_path or DB_PATH)

# ---------------------------------------------------------------------------
# Public-facing tools
# ---------------------------------------------------------------------------

def get_snapshot_id(org_name: str, year: int, date_label: str, *, db_path: str = DB_PATH) -> int:
    """Return the *snapshot_id* for the given organization / year / date label.

    The lookup is **case-insensitive** for both *org_name* and *date_label*.
    Raises *ValueError* if no matching snapshot exists.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT s.snapshot_id
          FROM snapshots         AS s
          JOIN organizations     AS o ON s.org_id = o.org_id
         WHERE lower(o.org_name) = lower(?)
           AND s.year            = ?
           AND lower(s.date_label) = lower(?)
        """,
        (org_name, year, date_label),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Snapshot not found for org='{org_name}', year={year}, date_label='{date_label}'."
        )
    return int(row[0])


def list_liability_categories(snapshot_id: int, *, db_path: str = DB_PATH) -> List[str]:
    """Return a list of category names available under *snapshot_id* (lower-cased)."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT lower(category_name)
          FROM liabilities
         WHERE snapshot_id = ?
         ORDER BY 1
        """,
        (snapshot_id,),
    )
    res = [row[0] for row in cur.fetchall()]
    conn.close()
    return res


def get_liability_amount(snapshot_id: int, category_name: str, *, db_path: str = DB_PATH) -> float:
    """Return the numeric amount (in millions) for *category_name* within *snapshot_id*."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
          FROM liabilities
         WHERE snapshot_id = ?
           AND lower(category_name) = lower(?)
        """,
        (snapshot_id, category_name),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No liability entry for snapshot_id={snapshot_id} & category='{category_name}'."
        )
    return float(row[0])


def sum_liabilities(snapshot_id: int, *, db_path: str = DB_PATH) -> float:
    """Aggregate *all* liability amounts found under the specified *snapshot_id*."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(amount_millions)
          FROM liabilities
         WHERE snapshot_id = ?
        """,
        (snapshot_id,),
    )
    val = cur.fetchone()[0]
    conn.close()
    if val is None:
        raise ValueError(f"No liabilities recorded for snapshot_id={snapshot_id}.")
    return float(val)

# ------------------ Utility helper shared with the minimal env --------------

def calculate_percentage(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Return *numerator / denominator* expressed as a percentage string (e.g., "64%")."""
    if denominator == 0:
        raise ZeroDivisionError("Attempted to divide by zero when calculating percentage.")
    pct = numerator / denominator * 100.0
    if round_to_int:
        pct = round(pct)
    if pct.is_integer():
        return f"{int(pct)}%"
    return f"{pct}%"

# ---------------------------------------------------------------------------
# Distractor / nice-to-have tools (not required for the canonical plan)
# ---------------------------------------------------------------------------

def get_average_liability_for_org(org_name: str, category_name: str, *, db_path: str = DB_PATH) -> float:
    """Return the arithmetic mean of *category_name* liabilities across **all** snapshots
    for *org_name* and **all years**.  Intended as a distractor.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(l.amount_millions)
          FROM liabilities l
          JOIN snapshots s  ON l.snapshot_id = s.snapshot_id
          JOIN organizations o ON s.org_id = o.org_id
         WHERE lower(o.org_name) = lower(?)
           AND lower(l.category_name) = lower(?)
        """,
        (org_name, category_name),
    )
    val = cur.fetchone()[0]
    conn.close()
    if val is None:
        raise ValueError(
            f"No liability data for org='{org_name}', category='{category_name}'."
        )
    return float(val)


def list_organizations(*, db_path: str = DB_PATH) -> List[str]:
    """Return alphabetically sorted organization names (purely cosmetic)."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT org_name FROM organizations ORDER BY lower(org_name);")
    orgs = [row[0] for row in cur.fetchall()]
    conn.close()
    return orgs
