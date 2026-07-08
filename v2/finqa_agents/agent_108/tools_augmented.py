"""tools_augmented.py
---------------------------------
A richer toolset for interacting with the **augmented** synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

The tools purposefully expose information in small, composable chunks so that
an agent has to chain several of them to arrive at the final answer.  Several
helper / distraction tools are also provided – they return correct values but
are *not* necessary for solving the target task (portion of approved
securities that has already been issued).

All DB connections are opened *read-only* for safety.  The location of the
SQLite file can be configured through the environment variable
`SYNTHETIC_FINANCE_DB` (falls back to `synthetic_finance.db`).
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# DB helper
# ---------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a READ-ONLY SQLite connection to the synthetic database."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic database not found at '{DB_PATH}'. Did you run the generator?"
        )
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Core (useful) tools – needed to compute the answer
# ---------------------------------------------------------------------------

def list_plan_ids(only_approved: bool | None = None) -> List[int]:
    """Return every plan_id in the `plans` table.

    Args:
        only_approved: If True, return only plans that have `approved=1`.
                        If False, return only unapproved plans (`approved=0`).
                        If None, return all plans regardless of approval.
    """
    query = "SELECT plan_id FROM plans"
    params: Tuple = ()
    if only_approved is True:
        query += " WHERE approved = 1"
    elif only_approved is False:
        query += " WHERE approved = 0"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_plan_name(plan_id: int) -> str:
    """Given a plan_id, return its human-readable name."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM plans WHERE plan_id = ?;", (plan_id,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"plan_id {plan_id} does not exist")
    return row[0]


def get_issued_securities(plan_id: int) -> int:
    """Return the *issued / outstanding* securities for the specified plan."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT issued FROM plan_issuances WHERE plan_id = ?;", (plan_id,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Missing issuance data for plan_id {plan_id}")
    return int(row[0])


def get_remaining_authorised_securities(plan_id: int) -> int:
    """Return the number of *authorised but NOT yet issued* securities."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT remaining FROM plan_authorisations WHERE plan_id = ?;",
            (plan_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Missing authorisation data for plan_id {plan_id}")
    return int(row[0])


def aggregate_issued_across_plans(plan_ids: List[int]) -> int:
    """Return the *sum* of issued securities for all provided plan_ids."""
    if not plan_ids:
        return 0
    placeholders = ",".join("?" for _ in plan_ids)
    query = f"SELECT SUM(issued) FROM plan_issuances WHERE plan_id IN ({placeholders});"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, plan_ids)
        row = cur.fetchone()
    return int(row[0] or 0)


def aggregate_remaining_across_plans(plan_ids: List[int]) -> int:
    """Return the *sum* of remaining authorised securities for all provided plans."""
    if not plan_ids:
        return 0
    placeholders = ",".join("?" for _ in plan_ids)
    query = f"SELECT SUM(remaining) FROM plan_authorisations WHERE plan_id IN ({placeholders});"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, plan_ids)
        row = cur.fetchone()
    return int(row[0] or 0)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – **not required** for the answer
# ---------------------------------------------------------------------------

def get_weighted_avg_exercise_price(plan_id: int) -> float:
    """Return the weighted-average exercise price for a given plan.
    This metric is *irrelevant* for the portion-issued computation but may
    look tempting to an uncareful agent.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT weighted_avg_ex_price FROM plan_exercise_prices WHERE plan_id = ?;",
            (plan_id,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Exercise price unavailable for plan_id {plan_id}")
    return float(row[0])


def list_historic_issuance_events(plan_id: int) -> List[Dict[str, int]]:
    """Retrieve *irrelevant* per-transaction issuance history rows.
    Returns a list like: [{"tx_date": "2021-01-15", "qty": 1000}, ...]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT tx_date, qty FROM historic_issuance_log WHERE plan_id = ? ORDER BY tx_date;",
            (plan_id,),
        )
        rows = cur.fetchall()
    return [{"tx_date": row[0], "qty": row[1]} for row in rows]


# ---------------------------------------------------------------------------
# Convenience composite tool – ALMOST solves the task but not completely
# ---------------------------------------------------------------------------

def get_totals_for_approved_plans() -> Dict[str, int]:
    """Return a dictionary with *two* keys – `issued` and `remaining` – that
    contain the aggregate figures for *approved* plans only.

    An agent will still have to compute the percentage on its own.
    """
    approved_ids = list_plan_ids(only_approved=True)
    issued_total = aggregate_issued_across_plans(approved_ids)
    remaining_total = aggregate_remaining_across_plans(approved_ids)
    return {"issued": issued_total, "remaining": remaining_total}


__all__ = [
    # core tools
    "list_plan_ids",
    "get_plan_name",
    "get_issued_securities",
    "get_remaining_authorised_securities",
    "aggregate_issued_across_plans",
    "aggregate_remaining_across_plans",
    # supplementary / distraction tools
    "get_weighted_avg_exercise_price",
    "list_historic_issuance_events",
    # convenience composite
    "get_totals_for_approved_plans",
]
