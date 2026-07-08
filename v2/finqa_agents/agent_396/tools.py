#!/usr/bin/env python3
"""
tools.py

A small toolbox that provides *abstract* data-access helpers the agent can
invoke.  The helpers hide all SQL details so that the agent reasons in terms
of business concepts (vintage year, calendar quarter, etc.) rather than raw
queries.

Only the minimal set of tools required to reach the answer for the current
exercise are exposed.  The agent will have to combine several of them (multi-
hop) to compute the final result.
"""

from __future__ import annotations

import datetime as _dt
import sqlite3 as _sqlite
from pathlib import Path as _Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helper: locate the database next to this file (the harness always
# generates it under the canonical name `synthetic_finance.db`).
# ---------------------------------------------------------------------------
_DB_PATH = _Path(__file__).resolve().parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Tool 1 – Calendar logic.
# ---------------------------------------------------------------------------

def get_quarter_end_date(year: int, quarter: int) -> str:
    """Return the *ISO-8601 date string* for the last day of *quarter* in *year*.

    Example: get_quarter_end_date(2012, 1) ➜ "2012-03-31".
    This allows the agent to translate business language ("first quarter 2012")
    into the exact key stored in the database.
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("Quarter must be 1, 2, 3, or 4.")

    month_last_day: List[Tuple[int, int]] = [  # (month, last_day)
        (3, 31),   # Q1
        (6, 30),   # Q2
        (9, 30),   # Q3
        (12, 31),  # Q4
    ]
    month, last_day = month_last_day[quarter - 1]
    return _dt.date(year, month, last_day).isoformat()


# ---------------------------------------------------------------------------
# Tool 2 – Business figure retrieval.
# ---------------------------------------------------------------------------

def get_repurchase_balance_millions(vintage_year: int, quarter_end_iso: str) -> int:
    """Fetch the unpaid-principal balance (in millions USD) for a given
    *vintage_year* and *quarter_end_iso* date.

    If no record exists, the function raises *KeyError*.
    """
    if not _Path(_DB_PATH).exists():
        raise FileNotFoundError(
            f"Database file not found at {_DB_PATH}. Did you run the generator?"
        )

    with _sqlite.connect(_DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT balance_millions
              FROM repurchase_claims
             WHERE vintage_year = ? AND quarter_end = ?
            """,
            (vintage_year, quarter_end_iso),
        )
        row = cur.fetchone()

    if row is None:
        raise KeyError(
            f"No repurchase-claim entry for vintage {vintage_year} and date {quarter_end_iso}."
        )
    return int(row[0])


# ---------------------------------------------------------------------------
# What the agent will actually see when introspecting the module.
# ---------------------------------------------------------------------------
__all__ = [
    "get_quarter_end_date",
    "get_repurchase_balance_millions",
]