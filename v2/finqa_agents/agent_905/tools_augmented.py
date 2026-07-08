"""
Extended toolset for interacting with the *augmented* synthetic_finance.db
produced by ``synthetic_db_generator_augmented.py``.

The schema is intentionally more granular.  In order to obtain a single
operating-lease payment the caller must first translate a *year label* (e.g.
"2016") into its *year_id*, then query the operating_lease_payments table.
Likewise, to obtain the total minimum future lease payments one must translate
"operating" into its *category_id* before querying the lease_totals table.

Only those abstractions are exposed here.  They are just sufficient to reach
(the long way) the information needed to answer the target question, while
also leaving plenty of room for an agent to get distracted by other helper
functions that are irrelevant to the answer.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _db_path() -> str:
    """Return path to SQLite database, overridable via $SYNTH_DB_PATH."""
    return os.environ.get("SYNTH_DB_PATH", "synthetic_finance.db")


def _execute(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(_db_path()) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools – the *intended* path
# ---------------------------------------------------------------------------

def get_year_id(year_label: str) -> Optional[int]:
    """Return the internal *id* for a given *year_label* (e.g. "2016")."""
    rows = _execute("SELECT id FROM years WHERE label = ?", (year_label,))
    return rows[0][0] if rows else None


def get_operating_lease_payment_by_year_id(year_id: int) -> Optional[int]:
    """Given a *year_id*, return the operating-lease payment (in thousands)."""
    rows = _execute(
        "SELECT payment FROM operating_lease_payments WHERE year_id = ?", (year_id,)
    )
    return rows[0][0] if rows else None


def get_category_id(category_name: str) -> Optional[int]:
    """Return the internal *id* for a lease *category* (e.g. "operating")."""
    rows = _execute("SELECT id FROM lease_categories WHERE name = ?", (category_name,))
    return rows[0][0] if rows else None


def get_total_future_payments_for_category(category_id: int) -> Optional[int]:
    """Return the *total minimum future payments* for the given *category_id*."""
    rows = _execute(
        "SELECT amount FROM lease_totals WHERE category_id = ?", (category_id,)
    )
    return rows[0][0] if rows else None


# ---------------------------------------------------------------------------
# Distractor / supplementary helpers that are *not* needed to solve the task
# ---------------------------------------------------------------------------

def get_finance_lease_payment_by_year_id(year_id: int) -> Optional[int]:
    """Distractor: finance-lease payment for the given year_id (in thousands)."""
    rows = _execute(
        "SELECT payment FROM finance_lease_payments WHERE year_id = ?", (year_id,)
    )
    return rows[0][0] if rows else None


def list_all_year_labels() -> List[str]:
    """Return every year label present in the years table, ordered ascending."""
    rows = _execute("SELECT label FROM years ORDER BY label")
    return [r[0] for r in rows]


def list_lease_categories() -> List[str]:
    """Return the names of every lease category (operating, finance, etc.)."""
    rows = _execute("SELECT name FROM lease_categories ORDER BY name")
    return [r[0] for r in rows]


def get_notes_receivable() -> List[Tuple[str, int, float]]:
    """Completely irrelevant: return all rows of the notes_receivable table."""
    return _execute("SELECT counterparty, principal, rate FROM notes_receivable")
