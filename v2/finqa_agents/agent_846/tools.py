#!/usr/bin/env python3
"""
A thin abstraction layer ("tools") that an agent can use to reason about the
impact of various actuarial-assumption changes on pension expense.  The tools
hide the underlying SQLite database and expose a handful of focused helper
functions.  They are intentionally designed so the agent will typically need
multiple hops to obtain the final answer to the question of interest.

Database file
-------------
The database is assumed to be the one produced by ``synthetic_db_generator.py``
and, by default, lives at ``synthetic_finance.db`` in the current working
directory.  All helper functions open the DB in read-only mode for safety.

Exposed tools
-------------
1. list_assumption_changes() -> list[str]
   Return the textual description of every assumption change contained in the
   database.  This helps the agent discover which identifiers exist without
   knowing them in advance.

2. get_impact_for_assumption(change_description: str) -> float
   Given the *exact* description as it appears in the DB, return the associated
   impact on 2015 pension expense (in millions of USD).

3. compare_values(value_a: float, value_b: float) -> str
   A tiny arithmetic helper that returns one of the strings "greater",
   "equal" or "less" describing the relation of *value_a* to *value_b*.
   The agent can use it to evaluate which impact is larger after retrieving
   the two values separately.

These three tools are sufficient for an agent to arrive at the correct answer
but still require at least a two-step reasoning chain (discover → retrieve →
compare).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Internal utility
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")  # default location created earlier


def _get_connection():
    """Open the SQLite DB in read-only mode and return the connection."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH.resolve()}', but it does not exist."
        )
    # URI allows read-only mode with immutable flag (safer in concurrent runs)
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_assumption_changes() -> List[str]:
    """Return all textual assumption-change descriptions available."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT change_description FROM assumption_impacts;")
        rows = [r[0] for r in cur.fetchall()]
    return rows


def get_impact_for_assumption(change_description: str) -> float:
    """Return the impact (in millions) for a given assumption change.

    Parameters
    ----------
    change_description : str
        The exact text stored in the database (case sensitive match).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT impact_millions
            FROM assumption_impacts
            WHERE change_description = ?;
            """,
            (change_description,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No assumption change with description '{change_description}' found."
        )
    return float(row[0])


def compare_values(value_a: float, value_b: float) -> str:
    """Compare two numeric values.

    Returns
    -------
    str
        "greater"  if value_a >  value_b
        "equal"    if value_a == value_b
        "less"     if value_a <  value_b
    """
    if value_a > value_b:
        return "greater"
    if value_a < value_b:
        return "less"
    return "equal"


# ---------------------------------------------------------------------------
# Optional: demo when executed directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Quick demonstration (not part of the tool interface)
    print("Available assumption changes:")
    for desc in list_assumption_changes():
        print("  -", desc)

    dr_desc = ".5% decrease in discount rate"
    lr_desc = ".5% decrease in expected long-term return on assets"
    dr_impact = get_impact_for_assumption(dr_desc)
    lr_impact = get_impact_for_assumption(lr_desc)
    cmp = compare_values(dr_impact, lr_impact)
    print(f"Impact {dr_impact} vs {lr_impact} => {cmp}")