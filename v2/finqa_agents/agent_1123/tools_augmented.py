"""tools_augmented.py

Extended toolkit for the augmented synthetic refinery-capacity environment.
Each function exposed in this file is a stand-alone *tool* that a language-model
agent can invoke.  The tools purposefully expose only small, task-focused pieces
of information so that an agent has to compose several of them (multi-hop
reasoning) to reach the final answer.

The underlying data live in the SQLite database built by
synthetic_db_generator_augmented.py and follow this schema (simplified):

    refineries(id, city, state, full_location)
    refining_capacity(id, refinery_id, year, capacity_kbpd)
    refinery_products(id, refinery_id, product)        -- purely distractor

The *direct* SQLite queries are hidden from the agent; instead, helper functions
below perform the queries and return ordinary Python data structures.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Sequence, Union

###############################################################################
# Internal helpers (NOT visible to the agent)                                #
###############################################################################
_DB_PATH = Path("synthetic_finance.db")


def _query_db(query: str, params: Union[Sequence, tuple] = ()) -> List[sqlite3.Row]:
    """Run a read-only SQL query and return the fetched rows (sqlite3.Row)."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' not found. Run the database "
            "generator first (synthetic_db_generator_augmented.py)."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Public agent tools                                                         #
###############################################################################

# NOTE: Every public function is meant to be callable by a language-model
# agent.  Please keep the signatures simple (positional / keyword-only args of
# basic Python types) and make the doc-strings self-contained.


def search_refineries(keyword: str) -> List[Dict[str, Union[int, str]]]:
    """Return a list of refineries whose *full_location* contains *keyword*.

    *keyword* matching is case-insensitive and can be any substring such as
    "Robinson" or "Illinois".  Each list element is a dict with the keys:
        {"refinery_id": <int>, "full_location": <str>}.

    If no refinery matches the keyword the function returns an empty list.
    """
    rows = _query_db(
        """
        SELECT id AS refinery_id, full_location
        FROM refineries
        WHERE LOWER(full_location) LIKE '%' || LOWER(?) || '%'
        """,
        (keyword,),
    )
    return [{"refinery_id": r["refinery_id"], "full_location": r["full_location"]} for r in rows]


def list_refinery_ids_by_year(year: int) -> List[int]:
    """Return the *ids* of all refineries that have capacity data for *year*."""
    rows = _query_db(
        """
        SELECT DISTINCT refinery_id
        FROM refining_capacity
        WHERE year = ?
        ORDER BY refinery_id
        """,
        (year,),
    )
    return [r["refinery_id"] for r in rows]


def get_capacity_by_refinery_id(refinery_id: int, year: int) -> int:
    """Return the crude-oil refining capacity (kbpd) for *refinery_id* in *year*.

    Raises ValueError if the (refinery_id, year) combination does not exist.
    """
    rows = _query_db(
        """
        SELECT capacity_kbpd
        FROM refining_capacity
        WHERE refinery_id = ? AND year = ?
        """,
        (refinery_id, year),
    )
    if not rows:
        raise ValueError(f"No capacity entry for refinery_id={refinery_id} in year={year}.")
    return rows[0]["capacity_kbpd"]


# ---------------------------------------------------------------------------
# Utility helpers to encourage multi-hop reasoning
# ---------------------------------------------------------------------------

def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of the integers provided in *numbers*."""
    return sum(numbers)


def compute_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Return the string formatted percentage `part / whole * 100`.

    Example: compute_percentage(204, 1016) -> "20.1%"  (with precision=1)
    """
    if whole == 0:
        raise ValueError("Argument 'whole' must be non-zero.")
    pct = (part / whole) * 100
    return f"{pct:.{precision}f}%"

# ---------------------------------------------------------------------------
# Distractor / bonus information tools (NOT required for solving the task)
# ---------------------------------------------------------------------------

def get_major_products(keyword: str) -> List[str]:
    """Return the distinct product names produced by any refinery whose
    *full_location* matches the *keyword* (case-insensitive substring search).

    This tool is *irrelevant* for calculating capacities but may entice the
    agent to explore extra paths, thereby making the environment noisier.
    """
    rows = _query_db(
        """
        SELECT DISTINCT rp.product
        FROM refineries AS r
        JOIN refinery_products AS rp ON rp.refinery_id = r.id
        WHERE LOWER(r.full_location) LIKE '%' || LOWER(?) || '%'
        ORDER BY rp.product
        """,
        (keyword,),
    )
    return [row["product"] for row in rows]
