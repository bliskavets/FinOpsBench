"""tools_augmented.py
A richer layer of helper-functions ("tools") built on top of the augmented
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.
Every public function in the *__all__* list is intended to be callable by an
LLM-style agent.  No direct SQL access is exposed to the agent – all database
interaction happens inside these abstractions.

The key facts an agent will need for the current question (portion of the
beginning balance represented by adjustments) are deliberately obtainable only
through *multiple* tool invocations, while a handful of extra tools are added
as distracting – yet perfectly valid – alternatives.
"""

from __future__ import annotations

import sqlite3
from typing import List, Dict, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a read-only connection to the sqlite file."""
    # Using URI mode to enforce read-only behaviour so that tools cannot tamper
    # with the datastore even if mis-used.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _get_movement_type_id(type_name: str) -> int:
    """Fetch the primary-key ID for a given movement-type name (case-insensitive)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM movement_types
            WHERE LOWER(name) = LOWER(?)
            """,
            (type_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown movement type: {type_name}")
        return int(row[0])


def _query_single_balance(balance_date: str) -> float:
    """Return the `balance_amount` (thousands USD) for a specific ISO date."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_amount
            FROM accrual_balances
            WHERE balance_date = ?
            LIMIT 1;
            """,
            (balance_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No balance recorded for date {balance_date}")
        return float(row[0])

# ---------------------------------------------------------------------------
# PUBLIC TOOL FUNCTIONS
# ---------------------------------------------------------------------------

# 1. Balances ---------------------------------------------------------------

def get_balance_on(date_iso: str) -> float:
    """Return the accrual balance (in thousands USD) that was reported on the given date.

    Args:
        date_iso: Calendar date in the format YYYY-MM-DD (e.g. "2012-05-31").

    Returns:
        Float dollar amount (positive value).
    """
    return _query_single_balance(date_iso)


def get_beginning_balance_2012() -> float:
    """Convenience wrapper that returns the beginning balance on 2012-05-31."""
    return get_balance_on("2012-05-31")

# 2. Movement-related tools --------------------------------------------------

def list_all_movement_types() -> List[str]:
    """List every movement type that exists in the system (e.g. adjustment, payment)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM movement_types ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def list_movements_by_type(type_name: str) -> List[Dict[str, float]]:
    """Return every movement row of the specified type.

    Output list elements contain:
        * movement_date (str)
        * amount         (float, may be negative)
        * description    (str)
    """
    type_id = _get_movement_type_id(type_name)
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT movement_date, amount, description
            FROM accrual_movements
            WHERE movement_type_id = ?
            ORDER BY movement_date;
            """,
            (type_id,),
        )
        return [
            {"movement_date": d, "amount": a, "description": desc}
            for (d, a, desc) in cur.fetchall()
        ]


def total_amount_for_movement_type(
    type_name: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> float:
    """Compute the *total* amount for a particular movement type, optionally
    restricted to a date window [start_date, end_date]. Negative amounts reduce
    the accrual; positive amounts increase it.
    """
    type_id = _get_movement_type_id(type_name)
    query = "SELECT COALESCE(SUM(amount),0) FROM accrual_movements WHERE movement_type_id = ?"
    params: list = [type_id]
    if start_date is not None:
        query += " AND movement_date >= ?"
        params.append(start_date)
    if end_date is not None:
        query += " AND movement_date <= ?"
        params.append(end_date)

    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query + ";", params)
        return float(cur.fetchone()[0])

# Frequently used alias for the question at hand

def get_total_adjustments() -> float:
    """Return the total adjustments amount across the entire period."""
    return total_amount_for_movement_type("adjustment")

# 3. Generic math utility ----------------------------------------------------

def compute_percentage(numerator: float, denominator: float, decimal_places: int = 1) -> float:
    """Return |numerator| / |denominator| * 100, rounded to `decimal_places`."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator must not be zero when computing percentage.")
    return round(abs(numerator) / abs(denominator) * 100, decimal_places)

# 4. Distractor utilities ----------------------------------------------------

def list_open_insurance_claims() -> List[Dict[str, str]]:
    """Return metadata about open insurance claims (not needed for the main task)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ic.id, ip.insurer, ic.claim_date, ic.claimed_amount, ic.status
            FROM insurance_claims AS ic
            JOIN insurance_policies AS ip ON ip.id = ic.policy_id
            WHERE ic.status = 'open';
            """
        )
        return [
            {
                "claim_id": cid,
                "insurer": ins,
                "claim_date": dt,
                "claimed_amount": amt,
                "status": st,
            }
            for (cid, ins, dt, amt, st) in cur.fetchall()
        ]


def list_active_lawsuits() -> List[str]:
    """Return captions of lawsuits that are *not* dismissed (pure noise for this task)."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT caption FROM lawsuits WHERE status != 'dismissed';")
        return [row[0] for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# What tools are publicly exposed to an agent?
# ---------------------------------------------------------------------------
__all__ = [
    # Core data-path tools
    "get_balance_on",
    "get_beginning_balance_2012",
    "list_all_movement_types",
    "list_movements_by_type",
    "total_amount_for_movement_type",
    "get_total_adjustments",
    "compute_percentage",
    # Distractors / noise
    "list_open_insurance_claims",
    "list_active_lawsuits",
]
