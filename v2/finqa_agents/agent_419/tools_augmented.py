"""Step 6 – Augmented tool-layer abstraction for the *augmented* synthetic
finance database.

The schema now splits capital-expenditure figures into a *base* amount plus
any number of year-specific *adjustments*.  The tools below deliberately keep
SQL hidden from the agent and expose higher-level, task-oriented functions.
A correct reasoning path to the target answer (average yearly capital
expenditures for the *Corporate* segment in 2015 & 2014) requires at least
three tool invocations:

    1. compute_net_capex("Corporate", 2015)  → 25.0
    2. compute_net_capex("Corporate", 2014)  → 48.0
    3. average([...])                         → 36.5

Several extra helpers and obvious distractors are included so that the agent
has multiple avenues – and potential dead-ends – to explore.
"""

from __future__ import annotations

import sqlite3
from statistics import mean
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # default name produced by the generator

###############################################################################
# Internal helpers (not meant to be called directly by an agent)              #
###############################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a *new* connection to the SQLite database (autocommit mode)."""
    return sqlite3.connect(_DB_PATH)


def _fetchone(sql: str, params: Tuple) -> Tuple | None:
    with _get_connection() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchone()


def _fetchall(sql: str, params: Tuple) -> List[Tuple]:
    with _get_connection() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchall()


def _segment_id(segment: str) -> int:
    row = _fetchone("SELECT id FROM segments WHERE lower(name)=lower(?)", (segment,))
    if row is None:
        raise ValueError(f"Unknown segment: {segment!r}")
    return int(row[0])

###############################################################################
# Public tools                                                                #
###############################################################################

def list_segments() -> List[str]:
    """Return the names of all business segments present in the database."""
    rows = _fetchall("SELECT name FROM segments ORDER BY name", tuple())
    return [r[0] for r in rows]


def get_base_capex(segment: str, year: int) -> float:
    """Return the *base* capital-expenditure figure (in millions).

    The value excludes any reimbursements or other adjustments, which must be
    obtained separately via ``get_capex_adjustments``.
    """
    sid = _segment_id(segment)
    row = _fetchone(
        "SELECT amount FROM capex_base WHERE segment_id=? AND year=?", (sid, year)
    )
    if row is None:
        raise ValueError(f"No base cap-ex data for segment {segment!r} in {year}.")
    return float(row[0])


def get_capex_adjustments(segment: str, year: int, adj_type: str | None = None) -> List[float]:
    """Return a list of adjustment amounts (may be positive *or* negative).

    If *adj_type* is supplied, only adjustments of that specific type are
    returned; otherwise *all* adjustments for the segment & year are provided.
    """
    sid = _segment_id(segment)
    if adj_type is None:
        rows = _fetchall(
            "SELECT amount FROM capex_adjustments WHERE segment_id=? AND year=?",
            (sid, year),
        )
    else:
        rows = _fetchall(
            "SELECT amount FROM capex_adjustments WHERE segment_id=? AND year=? AND adj_type=?",
            (sid, year, adj_type),
        )
    return [float(r[0]) for r in rows]


def sum_numbers(numbers: List[float]) -> float:
    """Utility: arithmetic sum of a list of numbers."""
    return float(sum(numbers))


def average(numbers: List[float]) -> float:
    """Utility: arithmetic mean of *numbers* (requires at least one element)."""
    if not numbers:
        raise ValueError("Cannot compute average of an empty list.")
    return float(mean(numbers))


def compute_net_capex(segment: str, year: int) -> float:
    """Convenience wrapper that returns *base + sum(adjustments)* for the year."""
    base = get_base_capex(segment, year)
    adjustments = get_capex_adjustments(segment, year)
    total_adj = sum_numbers(adjustments) if adjustments else 0.0
    return base + total_adj

###############################################################################
# Distractor / non-essential tools                                            #
###############################################################################

def list_quarterly_capex(segment: str, year: int) -> List[Tuple[int, float]]:
    """Return [(quarter, amount), …] for informational (mostly irrelevant) use."""
    sid = _segment_id(segment)
    rows = _fetchall(
        "SELECT quarter, amount FROM quarterly_capex WHERE segment_id=? AND year=? ORDER BY quarter",
        (sid, year),
    )
    return [(int(q), float(a)) for q, a in rows]
