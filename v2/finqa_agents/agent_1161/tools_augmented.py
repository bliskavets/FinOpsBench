"""tools_augmented.py
Augmented toolset that operates on the *augmented* version of the
synthetic issuer-repurchase database created by
`synthetic_db_generator_augmented.py`.

The goal of these helpers is to expose just enough abstractions for an
LLM-based agent to be able to derive the figure requested in the
question, while at the same time *not* handing the solution outright.

Compared with the minimal tools (see tools.py) we purposely split the
logic into smaller units so that answering the question now requires
several hops:

1. First identify the *period identifiers* that fall into a particular
   date span; the agent receives opaque integer `period_id`s.
2. Next, convert every `period_id` into financial statistics (shares
   repurchased, price paid per share).
3. Only then can the agent calculate the cash outflow for each period
   and aggregate.

We additionally provide a handful of distracting utilities which are
perfectly valid yet irrelevant for the final answer – this forces better
reasoning from the agent.
"""
from __future__ import annotations

import datetime as _dt
import sqlite3 as _sqlite
from pathlib import Path
from typing import Dict, List, Tuple, Sequence, Any

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers
###############################################################################

def _ensure_db() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH}'. Make sure to run "
            "synthetic_db_generator_augmented.py first."
        )


def _fetch_rows(q: str, params: Sequence[Any] | Dict[str, Any] | None = None) -> List[_sqlite.Row]:
    """Run a read-only query and return rows as mapping objects."""
    _ensure_db()
    if params is None:
        params = ()
    conn = _sqlite.connect(_DB_PATH)
    conn.row_factory = _sqlite.Row
    try:
        cur = conn.execute(q, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

###############################################################################
# Public tool surface – these are the ONLY functions the agent sees.
###############################################################################

# --- 1) Discovering periods --------------------------------------------------

def list_period_ids_between(start_date: str, end_date: str) -> List[int]:
    """Return *IDs* of fiscal periods whose date window lies COMPLETELY
    inside the supplied inclusive range.

    Parameters
    ----------
    start_date, end_date : str
        ISO-8601 dates (YYYY-MM-DD).  Example:  ``"2018-10-01"``.
    """
    rows = _fetch_rows(
        """
        SELECT id
        FROM   periods
        WHERE  start_date >= :s AND end_date <= :e
        ORDER  BY start_date ASC
        """,
        {"s": start_date, "e": end_date},
    )
    return [int(r["id"]) for r in rows]


def get_period_label(period_id: int) -> str:
    """Translate a *period_id* to its human-readable label."""
    rows = _fetch_rows("SELECT label FROM periods WHERE id = ?", (period_id,))
    if not rows:
        raise ValueError(f"Unknown period_id: {period_id}")
    return str(rows[0]["label"])


def get_period_date_range(period_id: int) -> Tuple[str, str]:
    """Return the ``(start_date, end_date)`` tuple for *period_id*."""
    rows = _fetch_rows(
        "SELECT start_date, end_date FROM periods WHERE id = ?", (period_id,)
    )
    if not rows:
        raise ValueError(f"Unknown period_id: {period_id}")
    return str(rows[0]["start_date"]), str(rows[0]["end_date"])

# --- 2) Financial statistics --------------------------------------------------

def get_repurchase_statistics(period_id: int) -> Dict[str, float]:
    """Return a dictionary ``{"shares_purchased": int, "average_price": float}``."""
    rows = _fetch_rows(
        """
        SELECT shares_purchased, average_price
        FROM   repurchase_stats
        WHERE  period_id = :pid
        """,
        {"pid": period_id},
    )
    if not rows:
        raise ValueError(f"Repurchase stats missing for period_id={period_id}")
    r = rows[0]
    return {"shares_purchased": int(r["shares_purchased"]), "average_price": float(r["average_price"])}


def compute_cash_outflow(period_id: int) -> float:
    """Return *cash* spent (USD) for a single period."""
    stats = get_repurchase_statistics(period_id)
    return stats["shares_purchased"] * stats["average_price"]

# --- 3) Convenience utilities -------------------------------------------------

def usd_to_millions(amount_usd: float) -> float:
    """Convert US dollars to *millions* of US dollars (float)."""
    return amount_usd / 1_000_000.0

# --- 4) Distracting / red-herring helpers ------------------------------------

def list_board_authorisations() -> List[Tuple[str, float]]:
    """Return tuples ``(board_date, authorised_amount_millions)``.

    Totally irrelevant for the final numerical answer, yet looks useful
    at first glance.
    """
    rows = _fetch_rows(
        "SELECT board_date, authorised_amount FROM share_authorisations ORDER BY board_date ASC"
    )
    return [(str(r["board_date"]), float(r["authorised_amount"])) for r in rows]


def get_total_authorised_amount() -> float:
    """Sum of all board-authorised repurchase programmes (USD millions)."""
    rows = _fetch_rows("SELECT SUM(authorised_amount) AS tot FROM share_authorisations")
    return float(rows[0]["tot"])

###############################################################################
# Re-export public names
###############################################################################

__all__ = [
    # core workflow helpers
    "list_period_ids_between",
    "get_period_label",
    "get_period_date_range",
    "get_repurchase_statistics",
    "compute_cash_outflow",
    "usd_to_millions",
    # red-herring helpers
    "list_board_authorisations",
    "get_total_authorised_amount",
]
