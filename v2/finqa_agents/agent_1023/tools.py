#!/usr/bin/env python
"""
tools.py

Step 3:  Provide a minimal, human-readable tool layer that exposes only the
information required to compute the answer to the question

    "what is the total value of restricted stock units outstanding at
     October 30, 2010?"

Tools are intentionally simple wrappers around the underlying SQLite
`synthetic_finance.db` created by *synthetic_db_generator.py*.
Each tool hides SQL details from the agent and presents a concise,
semantically meaningful interface.

Two tools are sufficient for this stage:

1. get_units_outstanding(date_iso)
2. get_rsu_grant_fair_value(date_iso)

With these two pieces of information an agent (or the hand-written
`correct_plan.py`) can calculate:

    total value = units × weighted-average grant-date fair value per share

Both tools accept a date string in ISO-8601 format (YYYY-MM-DD).

NOTE: Tools do a *single* SQL query internally; no direct access to the
      database is exposed to the agent.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

# Default database location (created by synthetic_db_generator.py)
_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Utility to run a query that must return at most ONE row / ONE column."""
    con = sqlite3.connect(_DB_PATH)
    try:
        cur = con.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

def get_units_outstanding(date_iso: str) -> int:
    """
    Return the number of restricted stock units that are *outstanding* on
    the specified date.

    Parameters
    ----------
    date_iso : str
        Date in ISO-8601 format (e.g. "2010-10-30").

    Returns
    -------
    int
        The count of RSUs outstanding on that date.  If no record exists for
        the exact date, returns 0.
    """
    units = _fetch_single_value(
        """
        SELECT units
        FROM restricted_stock_unit_activity
        WHERE description LIKE 'restricted stock units outstanding%'
          AND activity_date = ?
        LIMIT 1;
        """,
        (date_iso,),
    )
    return int(units) if units is not None else 0


def get_rsu_grant_fair_value(date_iso: str) -> float:
    """
    Return the weighted-average grant-date fair value (USD per share) of the
    restricted stock units that are outstanding on the specified date.

    Parameters
    ----------
    date_iso : str
        Date in ISO-8601 format (e.g. "2010-10-30").

    Returns
    -------
    float
        Dollar value per RSU for the outstanding units on that date.  Returns
        0.0 if the information is unavailable.
    """
    value = _fetch_single_value(
        """
        SELECT grant_date_fair_value
        FROM restricted_stock_unit_activity
        WHERE description LIKE 'restricted stock units outstanding%'
          AND activity_date = ?
        LIMIT 1;
        """,
        (date_iso,),
    )
    return float(value) if value is not None else 0.0
