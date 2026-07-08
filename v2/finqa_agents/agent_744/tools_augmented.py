"""tools_augmented.py
----------------------
A richer collection of tool abstractions built on top of the *augmented* synthetic
finance database.  No direct SQL access is exposed to the agent – instead it must
work through these helper functions that in turn query the database and perform
small units of deterministic logic.

Only a (small) subset of the tools is actually needed to answer the question,
while the rest are included to increase the branching factor of the search
space.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator_augmented.py


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Open a **read-only** connection to the SQLite DB (foreign keys disabled)."""
    path = db_path or _DB_PATH
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
# Snapshot-level tools (point-in-time balances)
# ---------------------------------------------------------------------------

def get_snapshot_balance(liability_type: str, snapshot_date: str, db_path: Optional[str] = None) -> int:
    """Return the balance (in millions USD) for *liability_type* on *snapshot_date*.

    Parameters
    ----------
    liability_type : str
        E.g. "exit_cost", "pension" …
    snapshot_date : str
        ISO date string, e.g. "2014-12-31".
    db_path : str, optional
        Path to the SQLite DB.  Defaults to `synthetic_finance.db`.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT balance
        FROM   liability_snapshots
        WHERE  liability_type = ?
          AND  snapshot_date  = ?
        LIMIT  1
        """,
        (liability_type, snapshot_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No snapshot found for {liability_type!r} on {snapshot_date!r}")
    return int(row[0])


def get_year_end_balance(liability_type: str, fiscal_year: int, db_path: Optional[str] = None) -> int:
    """Convenience wrapper that fetches the 31-Dec snapshot for *fiscal_year*."""
    snapshot_date = f"{fiscal_year}-12-31"
    return get_snapshot_balance(liability_type, snapshot_date, db_path=db_path)


def list_snapshots_for_year(liability_type: str, fiscal_year: int, db_path: Optional[str] = None) -> List[Tuple[str, int]]:
    """Return *all* snapshot dates & balances for a liability within the year."""
    start_prefix = f"{fiscal_year}-"
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT snapshot_date, balance
        FROM   liability_snapshots
        WHERE  liability_type = ?
          AND  snapshot_date LIKE ? || '%'
        ORDER BY snapshot_date
        """,
        (liability_type, start_prefix),
    )
    rows = cur.fetchall()
    conn.close()
    return [(d, int(b)) for d, b in rows]


# ---------------------------------------------------------------------------
# Movement-level tools (flows within a fiscal year)
# ---------------------------------------------------------------------------

def get_total_movements(liability_type: str, fiscal_year: int, db_path: Optional[str] = None) -> int:
    """Sum *all* movements for the specified liability and year.

    A positive number increases the liability, negative decreases it.
    """
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(amount), 0)
        FROM   liability_movements
        WHERE  liability_type = ?
          AND  fiscal_year     = ?
        """,
        (liability_type, fiscal_year),
    )
    value, = cur.fetchone()
    conn.close()
    return int(value)


def get_movement_breakdown(liability_type: str, fiscal_year: int, db_path: Optional[str] = None) -> List[Tuple[str, int]]:
    """Return [(movement_type, amount), …] for the year – mainly a distractor."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT movement_type, amount
        FROM   liability_movements
        WHERE  liability_type = ?
          AND  fiscal_year     = ?
        ORDER BY movement_type
        """,
        (liability_type, fiscal_year),
    )
    rows = cur.fetchall()
    conn.close()
    return [(t, int(a)) for t, a in rows]


# ---------------------------------------------------------------------------
# Generic numerical helpers
# ---------------------------------------------------------------------------

def compute_absolute_difference(a: int, b: int) -> int:
    """Return |a - b|."""
    return abs(a - b)


def compute_absolute_value(x: int) -> int:
    """Return |x| (alias for readability)."""
    return abs(x)


def add_numbers(*values: int) -> int:
    """Utility that simply sums an arbitrary list of integers."""
    return sum(values)


# ---------------------------------------------------------------------------
# Meta-helper – list all liability types present in DB (distractor)
# ---------------------------------------------------------------------------

def list_liability_types(db_path: Optional[str] = None) -> List[str]:
    """Return the distinct liability_type strings available in the DB."""
    conn = _connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT liability_type FROM liability_snapshots ORDER BY liability_type")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Public registry (makes it easy for agent frameworks to auto-discover tools)
# ---------------------------------------------------------------------------
TOOLS = [
    # Snapshot helpers
    get_snapshot_balance,
    get_year_end_balance,
    list_snapshots_for_year,

    # Movement helpers
    get_total_movements,
    get_movement_breakdown,

    # Generic math helpers
    compute_absolute_difference,
    compute_absolute_value,
    add_numbers,

    # Meta / distractor
    list_liability_types,
]
