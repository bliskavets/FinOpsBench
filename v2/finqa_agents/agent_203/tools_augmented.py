"""tools_augmented.py
Augmented toolset for the synthetic finance environment.  These tools expose
*only high-level, business-meaningful* operations.  They purposely avoid giving
full SQL power to the agent.  Compared with the initial toolset these helpers
operate on the richer, multi-table schema created by
`synthetic_db_generator_augmented.py` and force the agent to chain several
calls in order to solve the task.

Available SQLite tables (all amounts are *millions of U.S. dollars*):
  • fiscal_periods(id, label, sort_order, is_aggregate)
  • lease_commitments(id, period_id, commitment_type, amount_mil)
  • guarantee_commitments (…)   ← pure distractor table

The answer can be reached via multiple hops:
  1. Resolve a textual period label (e.g. "fiscal 2021") to its internal id.
  2. Fetch the *operating* and *capital* lease figures for that id.
  3. Repeat for the aggregate “total noncancelable future lease commitments”.
  4. Compute the percentage in user-code.

Some extra utilities are provided as red-herrings or convenience wrappers.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to agents directly)
# ---------------------------------------------------------------------------

def _connect():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {DB_PATH}. Did you run the DB generator?"
        )
    return sqlite3.connect(str(DB_PATH))


def _fetch_one(query: str, params: Tuple) -> sqlite3.Row | None:
    """Run a SELECT that should return **one** row.  Returns None if no rows."""
    conn = _connect()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


# ---------------------------------------------------------------------------
# Core tools required to compute the answer
# ---------------------------------------------------------------------------

def get_period_id(label: str) -> int:
    """Return the unique internal id for a fiscal period name.

    Example: get_period_id("fiscal 2021") → 2
    Raises ValueError if the label is unknown.
    """
    row = _fetch_one(
        "SELECT id FROM fiscal_periods WHERE label = ?", (label,),
    )
    if row is None:
        raise ValueError(f"Fiscal period not found: {label}")
    return int(row["id"])


def get_lease_commitment(period_id: int, commitment_type: str) -> float:
    """Return the lease commitment (in millions) for a given period *id* and type.

    commitment_type must be either "operating" or "capital".
    """
    if commitment_type not in {"operating", "capital"}:
        raise ValueError("commitment_type must be 'operating' or 'capital'")

    row = _fetch_one(
        """
        SELECT amount_mil
        FROM lease_commitments
        WHERE period_id = ? AND commitment_type = ?
        """,
        (period_id, commitment_type),
    )
    if row is None:
        raise ValueError(
            f"Lease commitment not found for period_id={period_id}, type={commitment_type}"
        )
    return float(row["amount_mil"])

# ---------------------------------------------------------------------------
# Convenience but *not sufficient alone* – still requires chaining.
# ---------------------------------------------------------------------------

def list_all_period_labels() -> List[str]:
    """Return every period label present in the database (sorted by `sort_order`)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT label FROM fiscal_periods ORDER BY sort_order")
    labels = [row[0] for row in cur.fetchall()]
    conn.close()
    return labels


def search_periods(keyword: str) -> List[str]:
    """Return period labels that contain the given *keyword* (case-insensitive)."""
    kw = f"%{keyword.lower()}%"
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT label FROM fiscal_periods WHERE lower(label) LIKE ? ORDER BY sort_order",
        (kw,),
    )
    results = [row[0] for row in cur.fetchall()]
    conn.close()
    return results


# ---------------------------------------------------------------------------
# Distractor tool – completely unrelated to the answer
# ---------------------------------------------------------------------------

def get_random_guarantee_total() -> float:
    """Return the total of *all* guarantee commitments (pure distractor)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT SUM(amount_mil) FROM guarantee_commitments")
    total = cur.fetchone()[0] or 0.0
    conn.close()
    return float(total)


# ---------------------------------------------------------------------------
# __all__ for explicit export – agents should import *
# ---------------------------------------------------------------------------

__all__ = [
    "get_period_id",
    "get_lease_commitment",
    "list_all_period_labels",
    "search_periods",
    "get_random_guarantee_total",
]
