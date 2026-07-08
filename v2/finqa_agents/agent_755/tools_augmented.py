"""tools_augmented.py
A richer collection of helper functions ("tools") that operate over the
augmented SQLite database produced by `synthetic_db_generator_augmented.py`.
All functions are **pure**: no side-effects besides DB reads; they all open a
short-lived connection, run a query, close the connection and return a Python
object.

The overall design purpose is two-fold:
  1. Provide an *indirect* path – broken down into multiple hops – that an
     agent can chain together to compute the desired answer.
  2. Include several *decoy* helpers that look tempting but will lead to a
     wrong solution if the agent mis-applies them (e.g. summing every grant
     regardless of type).

Key abstractions that an *ideal* plan would use:
  • list_fiscal_years()                     – discover which fiscal years exist.
  • filter_years_in_range(start, end)       – narrow down to 2011-2013.
  • list_grant_types()                      – learn available grant types.
  • get_batch_ids(year, grant_type_name)    – fetch batch identifiers.
  • get_batch_shares(batch_id)              – retrieve "shares_granted" for a
                                              specific batch.
  • add_integers(list_of_ints)              – off-load arithmetic so the agent
                                              avoids reasoning mistakes.

Decoy helpers (clearly documented but *not* needed for the correct answer):
  • get_total_shares_any_type(year)         – sums ALL grant types → trap!
  • get_average_shares_for_year(year)       – unrelated metric.
"""
from __future__ import annotations

import sqlite3
from typing import List, Dict, Any

_DB_PATH = "synthetic_finance.db"
###############################################################################
# Low-level internal helper – not exposed to agents
###############################################################################

def _connect():
    """Return a *new* SQLite connection with FK enforcement on."""
    conn = sqlite3.connect(_DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
###############################################################################
# PUBLIC TOOLS (available to the agent)
###############################################################################

def list_fiscal_years() -> List[int]:
    """Return every fiscal year for which we have ANY grant information."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("""
        SELECT DISTINCT fy.year
        FROM fiscal_years AS fy
        JOIN grant_batches gb ON gb.year_id = fy.id
        ORDER BY fy.year ASC;
    """)
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years

def filter_years_in_range(start_year: int, end_year: int) -> List[int]:
    """Utility wrapper around list_fiscal_years that keeps the given interval."""
    return [y for y in list_fiscal_years() if start_year <= y <= end_year]

def list_grant_types() -> List[str]:
    """Return the textual names of every grant type present in the DB."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT type_name FROM grant_types ORDER BY type_name ASC;")
    types = [row[0] for row in cur.fetchall()]
    conn.close()
    return types

def get_batch_ids(year: int, grant_type_name: str) -> List[int]:
    """Return the *ids* of every batch of `grant_type_name` belonging to `year`."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT gb.id
        FROM grant_batches gb
        JOIN fiscal_years fy  ON fy.id  = gb.year_id
        JOIN grant_types  gt  ON gt.id  = gb.type_id
        WHERE fy.year = ? AND gt.type_name = ?
        ORDER BY gb.id ASC;
        """,
        (year, grant_type_name),
    )
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids

def get_batch_shares(batch_id: int) -> int:
    """Given a `batch_id`, return its numeric `shares_granted`."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT shares_granted FROM grant_batches WHERE id = ?;",
        (batch_id,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Batch ID {batch_id} not found in database")
    return row[0]

def add_integers(values: List[int]) -> int:
    """Deterministically return the arithmetic sum of *values*."""
    return sum(values)
###############################################################################
# ----------  BELOW: Potential decoy / trap helpers  -------------------------
###############################################################################

def get_total_shares_any_type(year: int) -> int:
    """Return TOTAL shares for *all* grant types in a fiscal year (decoy)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(gb.shares_granted)
        FROM grant_batches gb
        JOIN fiscal_years fy ON fy.id = gb.year_id
        WHERE fy.year = ?;
        """,
        (year,),
    )
    total = cur.fetchone()[0] or 0
    conn.close()
    return total

def get_average_shares_for_year(year: int) -> float:
    """Return the arithmetic mean of `shares_granted` across ALL batches (decoy)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(gb.shares_granted)
        FROM grant_batches gb
        JOIN fiscal_years fy ON fy.id = gb.year_id
        WHERE fy.year = ?;
        """,
        (year,),
    )
    avg_val = cur.fetchone()[0] or 0.0
    conn.close()
    return avg_val
