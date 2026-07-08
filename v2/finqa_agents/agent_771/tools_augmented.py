"""tools_augmented.py
=================================
A richer set of *tool functions* that sit on top of the augmented
`synthetic_finance.db` created by `synthetic_db_generator_augmented.py`.

The philosophy is to expose **small, composable abstractions** that force an
agent to chain multiple calls in order to arrive at the final answer.  At the
same time, every tool is narrowly focused and documented so that an agent can
reason about which one to invoke next.

Only these public functions are meant to be visible to the external agent.  A
private helper (`_run_query`) encapsulates direct SQL access so that the agent
cannot bypass the abstraction layer.
"""

from __future__ import annotations  # for Python 3.8-3.9 compatibility of type hints

import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # default path used by the DB generators


def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a read-only SQL query against the finance DB and return all rows.
    This function is *not* exposed outside this module; it exists purely so
    that the public tool functions remain single-purpose and easy to reason
    about.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

# 1) Lightweight discovery helpers ------------------------------------------------

def list_company_names() -> List[str]:
    """Return a sorted list of all company names present in the database."""
    rows = _run_query("SELECT name FROM companies ORDER BY name")
    return [r[0] for r in rows]


def get_company_id(name: str) -> Optional[int]:
    """Retrieve the *numeric* primary-key ID for the given company name.
    Returns `None` if the company cannot be found.
    """
    rows = _run_query("SELECT id FROM companies WHERE name = ?", (name,))
    return rows[0][0] if rows else None


def list_assumption_type_descriptions() -> List[str]:
    """Return every assumption-type description available (e.g. "expected volatility")."""
    rows = _run_query("SELECT description FROM assumption_types ORDER BY description")
    return [r[0] for r in rows]


def get_assumption_type_id(description: str) -> Optional[int]:
    """Look up the numeric ID for a given assumption-type *description*.  If the
    description does not exist, `None` is returned.
    """
    rows = _run_query(
        "SELECT id FROM assumption_types WHERE description = ?", (description,)
    )
    return rows[0][0] if rows else None


# 2) Value-centric helpers ---------------------------------------------------------

def list_years_with_values(company_id: int, assumption_type_id: int) -> List[int]:
    """Return a sorted list of fiscal years for which a value exists for the given
    (company, assumption_type) pair.
    """
    rows = _run_query(
        """
        SELECT fiscal_year FROM assumption_values
        WHERE company_id = ? AND assumption_type_id = ?
        ORDER BY fiscal_year
        """,
        (company_id, assumption_type_id),
    )
    return [r[0] for r in rows]


def get_assumption_value(company_id: int, assumption_type_id: int, year: int) -> Optional[float]:
    """Fetch the numeric *value* stored for the specific (company, assumption_type, year).
    Returns `None` when the triplet does not exist.
    """
    rows = _run_query(
        """
        SELECT value FROM assumption_values
        WHERE company_id = ? AND assumption_type_id = ? AND fiscal_year = ?
        """,
        (company_id, assumption_type_id, year),
    )
    return rows[0][0] if rows else None


def get_all_values(company_id: int, assumption_type_id: int) -> List[Tuple[int, float]]:
    """Return *all* (year, value) pairs for the specified company & assumption type,
    ordered by year ascending.  This is convenient when an agent wants to scan
    historical trends before selecting specific years to compare.
    """
    rows = _run_query(
        """
        SELECT fiscal_year, value
        FROM assumption_values
        WHERE company_id = ? AND assumption_type_id = ?
        ORDER BY fiscal_year
        """,
        (company_id, assumption_type_id),
    )
    return [(r[0], r[1]) for r in rows]


# 3) Numeric utility helpers -------------------------------------------------------

def compute_percentage_change(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value* and return a
    human-readable string like "5.2%" rounded to the requested number of
    decimal places.

    Formula:  ((new − old) / old) × 100
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero when computing percentage change")
    change = (new_value - old_value) / old_value * 100.0
    return f"{round(change, decimals)}%"


# 4) Distractor / auxiliary helpers ----------------------------------------------

def get_average_assumption_value(company_id: int, assumption_type_id: int, start_year: int, end_year: int) -> Optional[float]:
    """Return the *average* value for the specified company/assumption across a
    contiguous fiscal-year range (inclusive).  Returns `None` if no rows exist
    within that range.  Although this helper is **not** needed to answer the
    benchmark question, its presence offers a tempting—but ultimately useless—
    path for the agent, thereby increasing the environment's complexity.
    """
    rows = _run_query(
        """
        SELECT AVG(value) FROM assumption_values
        WHERE company_id = ? AND assumption_type_id = ? AND fiscal_year BETWEEN ? AND ?
        """,
        (company_id, assumption_type_id, start_year, end_year),
    )
    avg_value = rows[0][0]
    return float(avg_value) if avg_value is not None else None
