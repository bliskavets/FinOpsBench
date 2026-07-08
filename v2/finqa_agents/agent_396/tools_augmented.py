#!/usr/bin/env python3
"""
tools_augmented.py

A richer toolbox that sits on top of the *augmented* SQLite database produced by
`synthetic_db_generator_augmented.py`.  The helpers abstract away the SQL layer
so that a reasoning agent works with domain-level concepts such as vintage
years, calendar quarters and investor categories.

The collection purposely contains both essential and purely decorative helpers
in order to (1) keep the correct solution reachable in several steps while
(2) injecting potential distractions for a naïve exploration strategy.
"""

from __future__ import annotations

import datetime as _dt
import sqlite3 as _sqlite
from pathlib import Path as _Path
from typing import Dict, List

# ---------------------------------------------------------------------------
# Locate the database – it is always generated under the canonical name that
# lives in the same directory as this module.
# ---------------------------------------------------------------------------
_DB_PATH = _Path(__file__).resolve().parent / "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal low-level helper – opens the DB in *read-only* mode.
# ---------------------------------------------------------------------------

def _connect_readonly() -> _sqlite.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite file not found at {_DB_PATH}. Run the generator first."
        )
    # URI syntax activates immutable read-only mode – protects the DB from
    # accidental writes coming from buggy agent code.
    return _sqlite.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Calendar helpers
# ---------------------------------------------------------------------------

def get_quarter_end_date(year: int, quarter: int) -> str:
    """Return the ISO-8601 date string (YYYY-MM-DD) representing the last day
    of *quarter* for *year*.

    Example
    -------
    >>> get_quarter_end_date(2012, 1)
    '2012-03-31'
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("Quarter must be between 1 and 4 inclusive.")
    month_last_day = [(3, 31), (6, 30), (9, 30), (12, 31)][quarter - 1]
    month, last_day = month_last_day
    return _dt.date(year, month, last_day).isoformat()


def get_previous_quarter_end_date(iso_date: str) -> str:
    """Given a *iso_date* that exists in the *quarter_ends* table, return the
    ISO string for the immediately preceding quarter.

    This relies on the authoritative dimension table rather than naïve date
    arithmetic so that agents can chain tool calls without replicating the DB
    logic on their side.
    """
    with _connect_readonly() as conn:
        row = conn.execute(
            """
            SELECT year, quarter
              FROM quarter_ends
             WHERE date_iso = ?
            """,
            (iso_date,),
        ).fetchone()
        if row is None:
            raise KeyError(f"Quarter-end {iso_date} not found in database.")
        year, quarter = map(int, row)

        # Roll back
        if quarter == 1:
            year -= 1
            quarter = 4
        else:
            quarter -= 1

        prev_iso = conn.execute(
            """
            SELECT date_iso FROM quarter_ends WHERE year = ? AND quarter = ?
            """,
            (year, quarter),
        ).fetchone()
        if prev_iso is None:
            raise KeyError("Previous quarter not present in database.")
        return str(prev_iso[0])


# ---------------------------------------------------------------------------
# Dimension-table helpers (decorative but can be useful)
# ---------------------------------------------------------------------------

def list_investor_types() -> List[str]:
    """Return the list of investor-type labels present in the DB."""
    with _connect_readonly() as conn:
        rows = conn.execute("SELECT name FROM investor_types ORDER BY name;").fetchall()
    return [str(r[0]) for r in rows]


def list_available_quarter_ends() -> List[str]:
    """Return all quarter-end ISO strings held in the DB (ascending order)."""
    with _connect_readonly() as conn:
        rows = conn.execute("SELECT date_iso FROM quarter_ends ORDER BY date_iso;").fetchall()
    return [str(r[0]) for r in rows]


# ---------------------------------------------------------------------------
# Fact helpers – the meat of the exercise
# ---------------------------------------------------------------------------

def get_balances_by_investor(
    vintage_year: int, quarter_end_iso: str
) -> Dict[str, int]:
    """Return a mapping *investor-name ➜ balance_millions* for the given
    combination of *vintage_year* and *quarter_end_iso*.

    If the pair does not exist, an empty dict is returned so that an agent can
    probe the data safely without crashing.
    """
    sql = """
        SELECT it.name, rc.balance_millions
          FROM repurchase_claims rc
          JOIN vintages       v  ON v.id  = rc.vintage_id
          JOIN quarter_ends   qe ON qe.id = rc.quarter_id
          JOIN investor_types it ON it.id = rc.investor_type_id
         WHERE v.year      = ?
           AND qe.date_iso = ?
    """
    with _connect_readonly() as conn:
        rows = conn.execute(sql, (vintage_year, quarter_end_iso)).fetchall()

    return {name: int(bal) for name, bal in rows}


def get_total_balance_millions(vintage_year: int, quarter_end_iso: str) -> int:
    """Aggregate *all* investor rows to obtain the unresolved balance (in
    millions) for the requested vintage / quarter combination."""
    sql = """
        SELECT SUM(rc.balance_millions)
          FROM repurchase_claims rc
          JOIN vintages     v  ON v.id  = rc.vintage_id
          JOIN quarter_ends qe ON qe.id = rc.quarter_id
         WHERE v.year      = ?
           AND qe.date_iso = ?
    """
    with _connect_readonly() as conn:
        val = conn.execute(sql, (vintage_year, quarter_end_iso)).fetchone()[0]
    if val is None:
        raise KeyError(
            f"No repurchase-claim data for vintage {vintage_year} at {quarter_end_iso}."
        )
    return int(val)


# ---------------------------------------------------------------------------
# Built-ins presented to the agent
# ---------------------------------------------------------------------------
__all__ = [
    # Calendar helpers
    "get_quarter_end_date",
    "get_previous_quarter_end_date",
    # Dimension exploration
    "list_investor_types",
    "list_available_quarter_ends",
    # Data extraction
    "get_balances_by_investor",
    "get_total_balance_millions",
]
