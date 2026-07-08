"""
A richer set of helper tools that sit on top of the **augmented** synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

Rules this module adheres to (per the task definition):
-------------------------------------------------------
1.  *No* function exposes raw SQL execution to callers – every public helper
    encapsulates a very concrete, narrowly-scoped question.
2.  Only a subset of the helpers are actually required to solve the target
    question (Ingalls share of total backlog).  A handful of additional, fully
    working helpers are provided purely as noise / distraction.
3.  All monetary figures are expressed in **millions of USD** just like in the
    source narrative so that the maths stays simple (and consistent across
    tools).
"""
from __future__ import annotations

import sqlite3
from typing import List

__all__ = [
    # Core helpers required for the correct reasoning chain
    "list_available_years",
    "get_backlog_amount",
    "get_companywide_backlog_amount",
    # Auxiliary / noisy helpers (could mislead an agent)
    "get_contract_awards_value",
    "get_employee_headcount",
    "list_segments",
]

DB_PATH = "synthetic_finance.db"  # single source of truth for *all* tools


# ---------------------------------------------------------------------------
#                               INTERNAL HELPERS
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params=()):
    """Run a SELECT that must return exactly one row (else raises)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for given parameters")
        return row


def _fetch_optional(query: str, params=()):
    """Run a SELECT that may or may not return data – returns None if absent."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


# ---------------------------------------------------------------------------
#                               PUBLIC TOOLS
# ---------------------------------------------------------------------------

# ---- CORE tools ------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years for which backlog data exist."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM backlog_totals ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def get_backlog_amount(segment: str, year: int, category: str) -> float:
    """Return the backlog *amount* for a given (segment, year, category).

    Parameters
    ----------
    segment : str
        Business segment name, e.g. "Ingalls" (case-insensitive).
    year : int
        Fiscal year of interest, e.g. 2017.
    category : str
        Either "funded" or "unfunded" (case-insensitive).
    """
    if category.lower() not in {"funded", "unfunded"}:
        raise ValueError("category must be either 'funded' or 'unfunded'")

    row = _fetch_one(
        """
        SELECT bc.amount
        FROM   backlog_components   AS bc
        JOIN   segments             AS s  ON s.id = bc.segment_id
        WHERE  lower(s.name) = lower(?)
          AND  bc.year      = ?
          AND  lower(bc.category) = lower(?)
        """,
        (segment, year, category),
    )
    (amount,) = row
    return amount


def get_companywide_backlog_amount(year: int, category: str) -> float:
    """Return the company-wide backlog amount for *year* and *category*.

    Data come from the `backlog_totals` table that was pre-aggregated during
    DB creation.  Agents could in theory reproduce this by summing the segment
    rows via multiple calls, but providing a top-level helper keeps the API
    symmetric and opens alternative solution paths.
    """
    if category.lower() not in {"funded", "unfunded"}:
        raise ValueError("category must be either 'funded' or 'unfunded'")

    row = _fetch_one(
        """
        SELECT amount
        FROM   backlog_totals
        WHERE  year = ? AND lower(category) = lower(?)
        """,
        (year, category),
    )
    (amount,) = row
    return amount

# ---- NOISY / DISTRACTION tools --------------------------------------------

def get_contract_awards_value(segment: str, year: int) -> float:
    """Return the *annual* contract awards value for a segment (may be 0).

    Completely irrelevant for computing backlog shares but could bait an agent
    into the wrong rabbit hole.  Returns 0.0 when no record exists so that
    downstream code does not crash.
    """
    row = _fetch_optional(
        """
        SELECT ca.value
        FROM   contract_awards AS ca
        JOIN   segments        AS s ON s.id = ca.segment_id
        WHERE  lower(s.name) = lower(?) AND ca.year = ?
        """,
        (segment, year),
    )
    return float(row[0]) if row else 0.0


def get_employee_headcount(segment: str, year: int) -> int:
    """Return employee headcount for the given segment/year (noise)."""
    row = _fetch_optional(
        """
        SELECT ec.headcount
        FROM   employee_counts AS ec
        JOIN   segments        AS s ON s.id = ec.segment_id
        WHERE  lower(s.name) = lower(?) AND ec.year = ?
        """,
        (segment, year),
    )
    return int(row[0]) if row else 0


def list_segments() -> List[str]:
    """Return alphabetically-sorted list of all business segments."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM segments ORDER BY name;")
        return [row[0] for row in cur.fetchall()]