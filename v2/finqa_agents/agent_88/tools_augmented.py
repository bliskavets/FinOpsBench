"""tools_augmented.py

A richer collection of helper-functions built on top of the *augmented* synthetic
SQLite database created by `synthetic_db_generator_augmented.py`.
Each function is designed to be an *atomic tool* for an agentic LLM.  None of
these helpers exposes raw SQL; instead every one of them performs a narrowly
scoped query and returns structured Python data.

The toolkit makes it possible (but not always trivial) to discover how many
*distinct* tax years are *currently* involved in controversies.  A typical
multi-hop reasoning chain that leads to the correct answer could be:

1. Fetch authorities that have at least one **open** controversy case.
2. For each such authority, retrieve the list of **open** cases.
3. For each open case, obtain the **current** year-ranges (rows where
   `is_current = 1`).  Note that multiple authorities may cover identical
   periods, creating overlapping or duplicate ranges.
4. Expand every inclusive range into individual years.
5. Take the union of all years and count how many unique items there are.

Only steps 1–3 require database access; step 4 is pure Python.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Location of the SQLite database ------------------------------------------------
# The evaluation harness sets the env-var `SYNTHETIC_FINANCE_DB` to the correct
# path.  If it is missing (e.g. during manual testing) we fall back to the
# default file name used by the DB generator script.
# ---------------------------------------------------------------------------
DB_PATH: str = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Utility (internal) — obtain a DB connection #################################
###############################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection."""
    # SQLite has no built-in read-only mode via the Python driver, but we open
    # it as usual and trust the consumer not to mutate anything.
    return sqlite3.connect(DB_PATH)

###############################################################################
# TOOL 1 — List all tax authorities that currently have *open* controversy
#           cases.  Returns a list of authority names (strings).
###############################################################################

def list_authorities_with_open_cases() -> List[str]:
    """Return names of authorities that have at least one OPEN controversy case."""
    query = (
        """
        SELECT DISTINCT a.name
          FROM authorities AS a
          JOIN controversy_cases AS c ON c.authority_id = a.id
         WHERE c.status = 'open'
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query)
        rows = cur.fetchall()
    return [row[0] for row in rows]

###############################################################################
# TOOL 2 — For a given authority, fetch all *open* controversy cases.
#           Returns a list of (case_id, title) tuples.  If the authority name
#           is unknown or has no open cases, an empty list is returned.
###############################################################################

def get_open_cases_for_authority(authority_name: str) -> List[Tuple[int, str]]:
    """Return a list of (case_id, title) for OPEN cases linked to the authority."""
    query = (
        """
        SELECT c.id, c.title
          FROM controversy_cases AS c
          JOIN authorities AS a ON a.id = c.authority_id
         WHERE a.name = ?
           AND c.status = 'open'
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (authority_name,))
        rows = cur.fetchall()
    return [(row[0], row[1]) for row in rows]

###############################################################################
# TOOL 3 — Given a *case_id*, return all CURRENT year ranges (is_current = 1).
#           Each result is a (start_year, end_year) tuple.
###############################################################################

def get_current_year_ranges_for_case(case_id: int) -> List[Tuple[int, int]]:
    """Return all inclusive (start_year, end_year) tuples for the given case
    that are STILL under controversy (is_current = 1).
    """
    query = (
        """
        SELECT start_year, end_year
          FROM controversy_year_ranges
         WHERE case_id = ?
           AND is_current = 1
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (case_id,))
        rows = cur.fetchall()
    return [(row[0], row[1]) for row in rows]

###############################################################################
# TOOL 4 — Expand an inclusive (start_year, end_year) interval into the list
#           of discrete integer years.  A convenience pure-Python helper.
###############################################################################

def expand_year_range(start_year: int, end_year: int) -> List[int]:
    """Return a list of individual years between start_year and end_year.

    The direction of the interval is normalised, so (2005, 1999) is treated
    the same as (1999, 2005).
    """
    if start_year > end_year:
        start_year, end_year = end_year, start_year
    return list(range(start_year, end_year + 1))

###############################################################################
# Additional *distractor* tools ################################################
###############################################################################
# The following helpers exist to make the agent’s tool-selection problem a bit
# harder.  They are not necessary for the optimal solution path.
###############################################################################

def list_foreign_authorities() -> List[str]:
    """Return authorities whose jurisdiction is *not* 'United States'."""
    query = "SELECT name FROM authorities WHERE jurisdiction <> 'United States'"
    with _get_connection() as conn:
        cur = conn.execute(query)
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_settled_cases_for_authority(authority_name: str) -> List[Tuple[int, str]]:
    """Return (case_id, title) tuples for cases whose status is *settled*."""
    query = (
        """
        SELECT c.id, c.title
          FROM controversy_cases AS c
          JOIN authorities AS a ON a.id = c.authority_id
         WHERE a.name = ?
           AND c.status = 'settled'
        """
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (authority_name,))
        rows = cur.fetchall()
    return [(row[0], row[1]) for row in rows]
