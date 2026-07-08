"""
Tools Module (augmented)
------------------------
Utility layer that exposes *safe*, high-level functions an agent can
call to inspect the augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

Design objectives for this toolset:
1.  Force multi-hop reasoning – important information is not revealed by
    a single call.  For example, a caller first needs an issuance → then
    its notes → then the coupon attached to a note → finally multiply.
2.  Add a handful of distracting helpers that lead to irrelevant data so
    that tool selection matters.
3.  Keep every call side-effect free and serialisable (pure read).

Each public function contains a clear docstring, so a language model can
infer how (and when) to employ it.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------

def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_all(sql: str, params: tuple = ()) -> List[sqlite3.Row]:
    conn = _connect()
    try:
        cur = conn.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


# ---------------------------------------------------------------------
# Public tools that an agent can invoke
# ---------------------------------------------------------------------

def list_issuances_by_year(year: int) -> List[Dict]:
    """Return every debt issuance that occurred in the given calendar *year*.

    Each element is a dictionary containing:
        id, issuance_date, description
    """
    rows = _fetch_all(
        """
        SELECT id, issuance_date, description
        FROM issuances
        WHERE strftime('%Y', issuance_date) = ?
        ORDER BY issuance_date
        """,
        (str(year),),
    )
    return [dict(r) for r in rows]


def get_notes_for_issuance(issuance_id: int) -> List[Dict]:
    """Given an *issuance_id*, return all associated notes.

    Returned dictionaries have:
        id, issuance_id, principal_mn, coupon_id, term_years, note_type
    """
    rows = _fetch_all(
        """
        SELECT id, issuance_id, principal_mn, coupon_id, term_years, note_type
        FROM notes
        WHERE issuance_id = ?
        ORDER BY id
        """,
        (issuance_id,),
    )
    return [dict(r) for r in rows]


def get_coupon_rate(coupon_id: int) -> float:
    """Return the *rate_pct* for a coupon identified by *coupon_id*."""
    rows = _fetch_all(
        """
        SELECT rate_pct
        FROM coupons
        WHERE id = ?
        """,
        (coupon_id,),
    )
    if not rows:
        raise ValueError(f"No coupon found for id={coupon_id}")
    return float(rows[0]["rate_pct"])


def compute_yearly_interest(principal_mn: float, coupon_rate_pct: float) -> float:
    """Pure helper – multiply *principal* (in millions) by coupon rate (%).

    Returns interest expense in millions USD.
    """
    return principal_mn * coupon_rate_pct / 100.0

# ---------------------------------------------------------------------
# Distraction / secondary helpers (could mislead an agent)
# ---------------------------------------------------------------------

def list_all_call_schedules() -> List[Dict]:
    """Return every call schedule entry – mostly irrelevant noise.
    Each row has: id, note_id, call_date, call_price_pct
    """
    rows = _fetch_all(
        """
        SELECT id, note_id, call_date, call_price_pct
        FROM call_schedules
        ORDER BY note_id, call_date
        """,
    )
    return [dict(r) for r in rows]


def list_all_coupons() -> List[Dict]:
    """Return all available coupon definitions (rate & fixed/floating flag)."""
    rows = _fetch_all(
        """
        SELECT id, rate_pct, fixed
        FROM coupons
        ORDER BY id
        """,
    )
    return [dict(r) for r in rows]
