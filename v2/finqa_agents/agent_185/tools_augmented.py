"""tools_augmented.py – Extended helper layer for the *augmented* synthetic
finance database.

All functions in this module are intended to be callable by an LLM-style agent
through the smol-agents tool-calling interface.  The raw SQLite database is NOT
exposed directly; every helper below encapsulates a very small, single-purpose
piece of logic.  Combining them in the correct order allows the agent to derive
non-trivial answers (e.g. multi-hop reasoning).  Several extra, potentially
misleading, helpers are also provided on purpose so that the shortest obvious
path is not always the only path.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple, Dict

# Location of the augmented SQLite database.  The orchestrator can override
# this at runtime via the environment variable if needed.
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ─────────────────────────────────────────────────────────────────────────────
# Low-level helpers (not intended to be called by an agent)
# ─────────────────────────────────────────────────────────────────────────────

def _connect():
    return sqlite3.connect(DB_PATH)

# ─────────────────────────────────────────────────────────────────────────────
# Public tools (visible to the agent)
# ─────────────────────────────────────────────────────────────────────────────

def fetch_project_id(project_name: str) -> int:
    """Return the *integer* internal identifier for the given *project_name*.

    An exception is raised if the project is not known.  The agent usually will
    combine this tool with :pyfunc:`list_cost_records` or other tools that work
    with the numeric ID.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT project_id
            FROM   projects
            WHERE  LOWER(project_name) = LOWER(?);
            """,
            (project_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown project name: {project_name}")
        return int(row[0])


def list_cost_records(project_id: int, *, year: int, cost_type: str = "R&D") -> List[Tuple[str, float]]:
    """Return all cost records for the given *project_id* and *year* that match
    *cost_type* (default = "R&D").

    The function yields a ``list`` with one entry per department:
    ``[(dept_name, amount_mln), …]``.  If no matching rows exist the list will
    be empty.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT d.dept_name, pc.amount_mln
            FROM   project_costs  pc
            JOIN   departments   d  ON d.dept_id = pc.dept_id
            WHERE  pc.project_id  = ?
              AND  pc.fiscal_year = ?
              AND  pc.cost_type   = ?;
            """,
            (project_id, year, cost_type),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]


def sum_costs(cost_records: List[Tuple[str, float]]) -> float:
    """Aggregate the *amount_mln* from ``cost_records`` (as returned by
    :pyfunc:`list_cost_records`) and return the total cost in millions.
    """
    return round(sum(amount for _dept, amount in cost_records), 4)


def compute_percentage_change(previous_value: float, current_value: float) -> str:
    """Compute the percent change from *previous_value* to *current_value* and
    return it as a human-readable string like ``"73%"`` (rounded to nearest
    integer).
    """
    if previous_value == 0:
        raise ValueError("Previous value is zero – cannot compute percentage change.")
    pct = (current_value - previous_value) / previous_value * 100.0
    return f"{round(pct)}%"

# ─────────────────────────────────────────────────────────────────────────────
# Supplementary / discovery helpers (may or may not be useful for the task)
# ─────────────────────────────────────────────────────────────────────────────

def list_all_projects() -> List[str]:
    """Return the *names* of every project in the database (alphabetical).
    Useful for exploration or validation steps.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT project_name FROM projects ORDER BY project_name ASC;")
        return [row[0] for row in cur.fetchall()]


def list_all_departments() -> List[str]:
    """Return a list with every department currently stored in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT dept_name FROM departments ORDER BY dept_name ASC;")
        return [row[0] for row in cur.fetchall()]


def get_marketing_cost(project_name: str, year: int) -> float:
    """Return the *Marketing* cost for *project_name* in *year* (if any).

    This is NOT needed for the main question but is provided so that the agent
    has to pick the correct cost_type ("R&D") explicitly.
    """
    pid = fetch_project_id(project_name)
    records = list_cost_records(pid, year=year, cost_type="Marketing")
    return sum_costs(records)
