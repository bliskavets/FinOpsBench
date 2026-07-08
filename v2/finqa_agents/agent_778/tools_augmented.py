"""tools_augmented.py
--------------------------------------------------
Extended tool-set that operates on the *augmented* synthetic database
constructed by `synthetic_db_generator_augmented.py`.

The goal is to offer a rich – and slightly noisy – API surface that an
agent can explore.  A *minimal* chain capable of answering the target
question (total parent-company guarantees for 2016) involves at least
TWO hops:
    1. Retrieve the guarantee-row identifiers for the relevant year that
       are flagged as `is_parent = 1`.
    2. For each identifier, obtain the monetary amount and aggregate.

Additional helper / distractor tools are provided to increase the search
space and difficulty.

Design choices
--------------
* Direct SQL is *not* exposed.  All access happens through small, typed
  functions (tools), each described via its docstring.
* All amounts are expressed in millions of U.S. dollars (MM USD).
* The module exports the dict `TOOLS` mapping user-visible names to
  callables so that the agent can dynamically discover them.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Tuple

###############################################################################
# SQLite connection helper (INTERNAL)                                         #
###############################################################################
_DB_PATH = Path("synthetic_finance.db")


def _query(sql: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Run a read-only SELECT against the DB and return the rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tool functions                                                       #
###############################################################################

# --- Core tools that form the *optimal* reasoning path ---------------------- #

def get_parent_guarantee_ids(year: int) -> List[int]:
    """Return the *row identifiers* in the `guarantees` table for which
    year == `year` *and* the guarantees were provided by the parent
    company (is_parent == 1).

    Example
    -------
    >>> get_parent_guarantee_ids(2016)
    [3, 4]    # (example ids – actual values depend on DB insertion order)
    """
    sql = """
        SELECT id
        FROM guarantees
        WHERE year = ? AND is_parent = 1
    """
    rows = _query(sql, (year,))
    return [int(r[0]) for r in rows]


def get_guarantee_amount_by_id(guarantee_id: int) -> float:
    """Given a primary-key `guarantee_id`, return the `amount_mm` field.

    If the ID does not exist, 0.0 is returned so that downstream code can
    handle it gracefully without raising.
    """
    sql = "SELECT amount_mm FROM guarantees WHERE id = ? LIMIT 1";
    rows = _query(sql, (guarantee_id,))
    return float(rows[0][0]) if rows else 0.0


def get_guarantee_type_name(guarantee_id: int) -> str:
    """Return the *textual* guarantee type (e.g., "lease_obligations") for
    the specified `guarantee_id`.  Useful for agents that want to display
    or log more interpretable information.
    """
    sql = """
        SELECT gt.name
        FROM guarantees g
        JOIN guarantee_type gt ON g.guarantee_type = gt.id
        WHERE g.id = ?
        LIMIT 1
    """
    rows = _query(sql, (guarantee_id,))
    return str(rows[0][0]) if rows else ""  # empty string on missing id

# --------------------------------------------------------------------------- #
# --- Supplementary / distractor tools ------------------------------------- #
# These increase the action space; they are *not* required for the optimal
# solution but could plausibly attract an unwary agent.                       #
# --------------------------------------------------------------------------- #

def list_years_with_any_guarantees() -> List[int]:
    """Return all distinct years that have at least one row in `guarantees`."""
    sql = "SELECT DISTINCT year FROM guarantees ORDER BY year;"
    rows = _query(sql)
    return [int(r[0]) for r in rows]


def total_subsidiary_guarantees(year: int) -> float:
    """Return the *aggregate* guarantees issued by subsidiaries (is_parent = 0)
    for the given year.  This is a distractor because the target question
    concerns *parent* guarantees.
    """
    sql = """
        SELECT SUM(amount_mm)
        FROM guarantees
        WHERE year = ? AND is_parent = 0
    """
    rows = _query(sql, (year,))
    total = rows[0][0]
    return float(total) if total is not None else 0.0


def get_source_notes(guarantee_id: int) -> str:
    """Fetch meta information (note text) tied to the guarantee row.  Purely
    cosmetic; exists to expand the tool universe.
    """
    sql = """
        SELECT note
        FROM guarantee_source
        WHERE guarantee_id = ?
        LIMIT 1
    """
    rows = _query(sql, (guarantee_id,))
    return str(rows[0][0]) if rows else ""

###############################################################################
# Public registry exported for the agent loader                               #
###############################################################################
TOOLS: Dict[str, Any] = {
    # Optimal-path tools
    "get_parent_guarantee_ids": get_parent_guarantee_ids,
    "get_guarantee_amount_by_id": get_guarantee_amount_by_id,
    "get_guarantee_type_name": get_guarantee_type_name,
    # Extra tools (potential distractions)
    "list_years_with_any_guarantees": list_years_with_any_guarantees,
    "total_subsidiary_guarantees": total_subsidiary_guarantees,
    "get_source_notes": get_source_notes,
}
