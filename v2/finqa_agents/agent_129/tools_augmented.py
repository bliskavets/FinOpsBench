"""tools_augmented.py – Abstractions on top of the *augmented* synthetic_finance.db
---------------------------------------------------------------------
The helper functions below expose a SAFE & NARROW interface that an LLM
agent can call in order to reason about Snap-on share sales.  The raw
SQL layer remains hidden – the agent can *only* use the declarative
functions documented here.

Desired design goals
--------------------
1. Multi-hop retrieval – the cash-flow impact must be calculated via at
   least two separate function calls per period (one for the share
   quantity, one for the price).
2. Distractions – a few additional helpers are provided that are *not*
   necessary to reach the solution but look plausible, forcing the
   agent to think.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"  # database expected to exist in CWD


# ---------------------------------------------------------------------------
# Internal helper – opens read-only connection (prevents accidental writes)
# ---------------------------------------------------------------------------


def _get_connection() -> sqlite3.Connection:
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  PUBLIC TOOLS (agent-visible)
# ---------------------------------------------------------------------------


def list_period_ids_for_fiscal_quarter(year: int, quarter: int) -> List[int]:
    """Return *all* period identifiers that belong to the given fiscal year & quarter.

    Example:
        list_period_ids_for_fiscal_quarter(2013, 4) -> [1, 2, 3]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id
            FROM periods
            WHERE fiscal_year = ? AND fiscal_quarter = ?
            ORDER BY start_date;
            """,
            (year, quarter),
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]


def get_shares_sold(period_id: int) -> int:
    """Return the *number of shares* sold in the specified period."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT shares_sold
            FROM transactions
            WHERE period_id = ?;
            """,
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No transaction found for period_id={period_id}.")
        return int(row[0])


def get_average_price(period_id: int) -> float:
    """Return the *average selling price per share* for the period in USD."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT avg_price
            FROM average_prices
            WHERE period_id = ?;
            """,
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No price found for period_id={period_id}.")
        return float(row[0])


# -----------------------------  DISTRACTOR TOOLS  ---------------------------
# The following helpers are *not* required to answer the question. They exist
# solely to widen the action space and make the environment a little trickier.


def get_period_date_range(period_id: int) -> Tuple[str, str]:
    """Return `(start_date, end_date)` for the period.  *Irrelevant to proceeds.*"""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT start_date, end_date
            FROM periods
            WHERE id = ?;
            """,
            (period_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No period found for id={period_id}.")
        return row[0], row[1]


def list_all_fiscal_years() -> List[int]:
    """Return every distinct fiscal year contained in the database."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT DISTINCT fiscal_year FROM periods ORDER BY fiscal_year;")
        return [int(r[0]) for r in cur.fetchall()]


# ---------------------------------------------------------------------------
__all__ = [
    "list_period_ids_for_fiscal_quarter",
    "get_shares_sold",
    "get_average_price",
    # distractors
    "get_period_date_range",
    "list_all_fiscal_years",
]
