"""tools_augmented.py
A richer set of abstractions on top of the *augmented* synthetic_finance.db that
was produced by `synthetic_db_generator_augmented.py`.

The goal is to force an agent to perform several hops in order to obtain the
relevant pieces of information (total outstanding amount and <1-year bucket for
long-term debt) while also providing a few distracting utilities that are NOT
needed for the solution.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

DB_PATH = "synthetic_finance.db"  # All augmented-tools access the DB at this path

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Core – multi-hop access to obligation data
# ---------------------------------------------------------------------------

def find_obligation_id(obligation_name: str) -> int:
    """
    Return the *internal* obligation_id that corresponds to the provided name.

    This is the first hop an agent typically needs to perform, because almost
    every other obligation-related tool requires the numeric id.
    """
    row = _fetch_one(
        "SELECT id FROM obligations WHERE lower(name)=lower(?)",
        (obligation_name,),
    )
    if row is None:
        raise ValueError(f"Obligation '{obligation_name}' not found")
    return row[0]


def get_obligation_master_data(obligation_id: int) -> Dict[str, str | int]:
    """
    Fetch master data (name, category, total_amt) for a given obligation_id.

    Returns a dict with keys: name, category, total_amt.
    """
    row = _fetch_one(
        "SELECT name, category, total_amt FROM obligations WHERE id=?",
        (obligation_id,),
    )
    if row is None:
        raise ValueError(f"No obligation with id={obligation_id}")
    return {"name": row[0], "category": row[1], "total_amt": row[2]}


def get_repayment_schedule(obligation_id: int) -> Dict[str, int]:
    """
    Return the entire bucketed repayment schedule for an obligation as a dict
    mapping bucket_label -> amount (all in thousands USD).
    """
    rows = _fetch_all(
        "SELECT bucket_label, amount FROM repayment_buckets WHERE obligation_id=?",
        (obligation_id,),
    )
    if not rows:
        raise ValueError(f"No repayment schedule for obligation id={obligation_id}")
    return {bucket: amt for bucket, amt in rows}


def get_bucket_amount(obligation_id: int, bucket_label: str) -> int:
    """
    Convenience wrapper that returns the amount scheduled within a single bucket
    for the specified obligation.  `bucket_label` is case-insensitive (e.g.,
    "LT1Y", "Y1_3", "Y3_5", "GT5Y").
    """
    row = _fetch_one(
        """
        SELECT amount FROM repayment_buckets
        WHERE obligation_id=? AND lower(bucket_label)=lower(?)
        """,
        (obligation_id, bucket_label),
    )
    if row is None:
        raise ValueError(
            f"Bucket '{bucket_label}' not found for obligation id={obligation_id}"
        )
    return row[0]

# ---------------------------------------------------------------------------
# Supplementary / distracting tools (NOT needed for the correct answer)
# ---------------------------------------------------------------------------

def list_obligations_by_category(category: str) -> List[str]:
    """Return a list of obligation *names* that belong to the specified category."""
    rows = _fetch_all(
        "SELECT name FROM obligations WHERE lower(category)=lower(?)",
        (category,),
    )
    return [r[0] for r in rows]


def get_market_sentiment(as_of: str) -> float:
    """
    Fetch the sentiment index for a given date (YYYY-MM-DD) from the `market_data`
    table.  This is completely unrelated to the question but can serve as a
    potential distraction for an agent.
    """
    row = _fetch_one(
        "SELECT sentiment_index FROM market_data WHERE as_of=?",
        (as_of,),
    )
    if row is None:
        raise ValueError(f"No market sentiment data for date {as_of}")
    return float(row[0])
