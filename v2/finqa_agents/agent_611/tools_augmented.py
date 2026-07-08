"""tools_augmented.py
---------------------------------
Extended abstraction layer on top of the *augmented* synthetic finance
SQLite database produced by ``synthetic_db_generator_augmented.py``.

The functions below purposefully expose granular, narrowly-scoped
capabilities so that an agent must chain **multiple tool calls** to arrive
at the final answer.  A few additional helpers are included that are *not*
required for the ground-truth solution; they act as red herrings to make
the search space larger.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Database location helper
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")


def _get_conn(db_path: Path = DB_PATH):
    """Return a *read-only* SQLite connection that auto-converts rows to
    dictionaries (column access by name)."""
    conn = sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Company-level utilities
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return all company names present in the database (alphabetical)."""
    with _get_conn() as conn:
        rows = conn.execute("SELECT name FROM companies ORDER BY name ASC;").fetchall()
    return [r[0] for r in rows]


def list_snapshot_years(company_name: str) -> List[int]:
    """List all *as_of_year* values for which *company_name* has a lease snapshot."""
    query = (
        """
        SELECT DISTINCT ls.as_of_year
        FROM   lease_snapshots ls
        JOIN   companies c ON c.company_id = ls.company_id
        WHERE  c.name = ?
        ORDER  BY ls.as_of_year ASC;
        """
    )
    with _get_conn() as conn:
        rows = conn.execute(query, (company_name,)).fetchall()
    return [int(r[0]) for r in rows]


def get_snapshot_id(company_name: str, as_of_year: int) -> int:
    """Return the *snapshot_id* for (*company_name*, *as_of_year*).
    Raises *ValueError* if the combination does not exist."""
    query = (
        """
        SELECT ls.snapshot_id
        FROM   lease_snapshots ls
        JOIN   companies c ON c.company_id = ls.company_id
        WHERE  c.name = ?
          AND  ls.as_of_year = ?;
        """
    )
    with _get_conn() as conn:
        row = conn.execute(query, (company_name, as_of_year)).fetchone()
    if row is None:
        raise ValueError(f"No snapshot found for company='{company_name}', year={as_of_year}.")
    return int(row[0])


# ---------------------------------------------------------------------------
# Period-level utilities
# ---------------------------------------------------------------------------

def list_period_labels(snapshot_id: int, exclude_total: bool = False) -> List[str]:
    """Return all period labels contained in *snapshot_id*.

    If *exclude_total* is *True*, the period labelled "total" is omitted.  The
    order of labels is the one used in the disclosure (ascending *payment_id*).
    """
    query = "SELECT period_label FROM lease_period_payments WHERE snapshot_id = ? ORDER BY payment_id ASC;"
    with _get_conn() as conn:
        rows = conn.execute(query, (snapshot_id,)).fetchall()
    labels = [r[0] for r in rows]
    if exclude_total:
        labels = [lbl for lbl in labels if lbl.lower() != "total"]
    return labels


def get_period_payment(snapshot_id: int, period_label: str) -> float:
    """Return the *amount_mn* for (*snapshot_id*, *period_label*).
    Raises *ValueError* if no such row exists."""
    query = (
        """
        SELECT amount_mn
        FROM   lease_period_payments
        WHERE  snapshot_id = ?
          AND  period_label = ?;
        """
    )
    with _get_conn() as conn:
        row = conn.execute(query, (snapshot_id, period_label)).fetchone()
    if row is None:
        raise ValueError(f"No payment row for snapshot_id={snapshot_id}, period_label='{period_label}'.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Generic math helper (carry-over from the minimal toolset)
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float, round_to: int = 0) -> str:
    """Return *numerator / denominator* formatted as a percentage string.

    Example::
        >>> calculate_percentage(282, 1941)
        '15%'
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; cannot compute percentage.")

    pct = numerator / denominator * 100.0
    pct_rounded = round(pct, round_to)
    if round_to == 0:
        return f"{int(pct_rounded)}%"
    else:
        return f"{pct_rounded}%"


# ---------------------------------------------------------------------------
# *Distractor* helpers – useful for some analyses but unnecessary for this
# particular question.  Included to enlarge the toolset search space.
# ---------------------------------------------------------------------------

def compute_average_payment_excl_total(snapshot_id: int) -> float:
    """Return the arithmetic mean of all period payments in *snapshot_id* *excluding* the 'total' row."""
    labels = list_period_labels(snapshot_id, exclude_total=True)
    if not labels:
        raise ValueError("Snapshot contains no period labels.")
    with _get_conn() as conn:
        placeholders = ",".join(["?"] * len(labels))
        query = f"SELECT AVG(amount_mn) FROM lease_period_payments WHERE snapshot_id = ? AND period_label IN ({placeholders});"
        row = conn.execute(query, (snapshot_id, *labels)).fetchone()
    return float(row[0])


# Exported names – what an agent will see/import.
__all__ = [
    "list_companies",
    "list_snapshot_years",
    "get_snapshot_id",
    "list_period_labels",
    "get_period_payment",
    "calculate_percentage",
    # Distractor
    "compute_average_payment_excl_total",
]