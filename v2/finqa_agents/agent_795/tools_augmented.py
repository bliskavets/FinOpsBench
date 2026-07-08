"""tools_augmented.py

Augmented toolkit for the synthetic finance environment
======================================================
This module exposes a richer – and potentially misleading – set of helper
functions that an autonomous agent can call.  Only *some* of them are needed
for the task at hand.  Others exist purely to enlarge the search space and
increase the likelihood of sub-optimal tool selection.

The database utilised by all tools is the one produced by
`synthetic_db_generator_augmented.py` (default name: `synthetic_finance.db`).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
from math import floor

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_FILE = "synthetic_finance.db"  # keep in sync with generator


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return an sqlite3 connection to the augmented synthetic DB."""
    db_path = Path(_DB_FILE)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Synthetic finance database not found at {db_path.resolve()}. "
            "Run the augmented DB generator first."
        )
    return sqlite3.connect(db_path)


# =============================================================================
#  Core tools – actually useful for solving the target question
# =============================================================================


def get_year_end_outstanding_shares(year: int) -> int:
    """Retrieve the number of shares outstanding on 31-Dec of `year`."""
    key = f"{year}-12-31"
    query = "SELECT shares_outstanding FROM shares_summary WHERE year_end = ?"

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (key,))
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No year-end record for {year}.")
    return int(row[0])


def compute_difference(start_value: int, end_value: int) -> int:
    """Compute the absolute difference `end_value − start_value`."""
    return end_value - start_value


def calculate_percentage(part: float, whole: float) -> float:
    """Return 100 * part / whole (raises if *whole* is zero)."""
    if whole == 0:
        raise ValueError("Denominator 'whole' cannot be zero.")
    return part / whole * 100.0


def truncate_to_integer(value: float) -> int:
    """Drop the fractional component of *value* (equivalent to ⌊value⌋ for positive numbers)."""
    return floor(value)


# =============================================================================
#  Distraction / supplementary tools – NOT required for the correct answer
# =============================================================================


def list_quarterly_balances(year: int) -> List[Dict[str, Any]]:
    """Return the 4 quarterly share counts for `year` from the *noisy* table.

    The data in this table is *not* guaranteed to reconcile with the official
    year-end figure.  It exists to lure inattentive agents into wrong tracks.
    """
    prefix = f"{year}Q"
    query = "SELECT quarter, shares_outstanding FROM quarterly_share_balance WHERE quarter LIKE ?"

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (f"{prefix}%",))
        rows = cur.fetchall()

    return [
        {"quarter": qtr, "shares_outstanding": int(shares)} for qtr, shares in rows
    ]


def get_share_events(year: int, event_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return share-related corporate actions for `year`.

    Parameters
    ----------
    year : int
        Calendar year to filter on.
    event_type : {"issue", "buyback", "cancellation", None}, optional
        If provided, only events of this type are returned.

    Notes
    -----
    Summing the share amounts here **will not** give the official year-end
    balance; the numbers are deliberately inconsistent.
    """

    base_query = "SELECT event_date, event_type, shares, description FROM share_events WHERE event_date LIKE ?"
    params = [f"{year}-%"]

    if event_type is not None:
        if event_type not in {"issue", "buyback", "cancellation", "split"}:
            raise ValueError("event_type must be one of the predefined categories.")
        base_query += " AND event_type = ?"
        params.append(event_type)

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(base_query, params)
        rows = cur.fetchall()

    return [
        {
            "event_date": d,
            "event_type": etype,
            "shares": int(shs),
            "description": desc,
        }
        for d, etype, shs, desc in rows
    ]


# Aliases (quality-of-life wrappers) -------------------------------------------------

get_year_end_balance = get_year_end_outstanding_shares  # pragma: alias

__all__ = [
    # core
    "get_year_end_outstanding_shares",
    "compute_difference",
    "calculate_percentage",
    "truncate_to_integer",
    # extras / distractors
    "list_quarterly_balances",
    "get_share_events",
]