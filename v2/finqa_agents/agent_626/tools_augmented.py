"""
Augmented set of tools that operate on the richer synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

Guiding principles
------------------
1.  Hide raw SQL from the LLM – it must rely on purpose-built abstractions.
2.  Expose *several* overlapping ways to reach the answer so that the agent
    needs to reason which calls (and in which order) yield the desired
    information.
3.  Provide a few tempting but ultimately irrelevant utilities to increase the
    chance of a wrong turn.

All monetary figures are returned as **integers representing whole US dollars**
so that any rounding / formatting decisions are made by the agent itself.
"""

from __future__ import annotations

import statistics
import sqlite3
from typing import Dict, List, Tuple

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools) -----------------------------------
# ---------------------------------------------------------------------------

def _ro_connection():
    """Return a *read-only* SQLite connection to the database file."""
    # For SQLite, URI + immutable=1 gives us a read-only connection and guards
    # against accidental writes.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro&immutable=1", uri=True)


def _period_seq(label: str) -> int:
    """Translate a period label (e.g. "2011") into its chronological seq_num."""
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT seq_num FROM periods WHERE label = ?", (label,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown period label: {label}")
    return int(row[0])


# ---------------------------------------------------------------------------
# Public tools --------------------------------------------------------------
# ---------------------------------------------------------------------------

# 1) Discovery helpers -------------------------------------------------------

def list_all_lease_types() -> List[str]:
    """Return every lease category stored in the database (e.g. "operating")."""
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM lease_types ORDER BY name")
    lease_types = [row[0] for row in cur.fetchall()]
    conn.close()
    return lease_types


def list_periods_with_commitments(lease_type: str) -> List[str]:
    """Return all period labels for which *some* commitment exists for the
    given lease_type.
    The list is chronological (ascending seq_num).
    """
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT p.label
        FROM commitments c
        JOIN lease_types l ON l.lease_id = c.lease_id
        JOIN periods      p ON p.period_id = c.period_id
        WHERE l.name = ?
        ORDER BY p.seq_num
        """,
        (lease_type,),
    )
    labels = [row[0] for row in cur.fetchall()]
    conn.close()
    return labels


def list_periods_between(start_label: str, end_label: str) -> List[str]:
    """Return all period labels between *inclusive* start_label and end_label.
    Works even if start_label > end_label chronologically – the output is
    always chronological.
    """
    start_seq = _period_seq(start_label)
    end_seq = _period_seq(end_label)
    if start_seq > end_seq:
        start_seq, end_seq = end_seq, start_seq  # swap

    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT label FROM periods WHERE seq_num BETWEEN ? AND ? ORDER BY seq_num",
        (start_seq, end_seq),
    )
    labels = [row[0] for row in cur.fetchall()]
    conn.close()
    return labels

# ---------------------------------------------------------------------------
# 2) Atomic value look-ups ---------------------------------------------------

def get_commitment_amount(lease_type: str, period_label: str) -> int:
    """Return the commitment amount for a (lease_type, period_label) pair.
    Raises ValueError if no such record exists.
    """
    conn = _ro_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.amount
        FROM commitments c
        JOIN lease_types l ON l.lease_id = c.lease_id
        JOIN periods      p ON p.period_id = c.period_id
        WHERE l.name = ? AND p.label = ?
        """,
        (lease_type, period_label),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No {lease_type!r} commitment for period {period_label!r}")
    return int(row[0])


# Convenience wrappers for common categories -------------------------------

def get_operating_commitment(period_label: str) -> int:
    """Shortcut for get_commitment_amount("operating", period_label)."""
    return get_commitment_amount("operating", period_label)


def get_capital_commitment(period_label: str) -> int:
    return get_commitment_amount("capital", period_label)


def get_sponsorship_commitment(period_label: str) -> int:
    return get_commitment_amount("sponsorship_other", period_label)

# ---------------------------------------------------------------------------
# 3) Aggregation utilities ---------------------------------------------------


def sum_commitments(lease_type: str, period_labels: List[str]) -> int:
    """Return the total USD amount for `lease_type` across the provided periods."""
    return sum(get_commitment_amount(lease_type, lbl) for lbl in period_labels)


def average_commitment(lease_type: str, period_labels: List[str]) -> float:
    """Compute the arithmetic mean for the given lease_type over period_labels.
    The result is a python float. NO rounding is applied – callers decide.
    """
    if not period_labels:
        raise ValueError("period_labels list must not be empty")
    total = sum_commitments(lease_type, period_labels)
    return total / len(period_labels)

# ---------------------------------------------------------------------------
# 4) *Distractor* statistics helpers ----------------------------------------


def median_commitment(lease_type: str, period_labels: List[str]) -> float:
    """Return the *median* (middle value) of the commitments – a red herring."""
    values = [get_commitment_amount(lease_type, p) for p in period_labels]
    return float(statistics.median(values))


def highest_commitment_period(lease_type: str) -> Tuple[str, int]:
    """Return the (period_label, amount) pair with the highest commitment for
    the chosen lease_type.  Often *not* the information needed for the task
    but may look tempting.
    """
    periods = list_periods_with_commitments(lease_type)
    amounts = [(p, get_commitment_amount(lease_type, p)) for p in periods]
    return max(amounts, key=lambda x: x[1])

# ---------------------------------------------------------------------------
# 5) Human-friendly helper (non-SQL) ----------------------------------------


def format_usd(value: float) -> str:
    """Return a string formatted with one decimal place (e.g., "16759.5")."""
    return f"{value:.1f}"
