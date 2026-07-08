"""
Augmented tool-set for the synthetic finance environment
=======================================================
These helpers expose **higher-level, business oriented** functionality on top
of the richer schema created in `synthetic_db_generator_augmented.py`.  By
splitting the path to the final answer (employee-growth rate) in several small
building blocks, we force an agent to chain multiple calls.

Tools overview (all safe side-effect-free functions):
----------------------------------------------------
1. list_departments(active_only=True) → List[str]
      Return the list of department *names*; optionally filter to active ones.

2. get_department_headcount(department_name, year) → int
      Head-count for a single department in a given fiscal year.

3. sum_headcounts(department_names, year) → int
      Aggregate helper that adds the numbers returned by (2).  Although an
      agent **could** manually loop over (2), providing this helper shortens
      the reasoning depth *after* it has identified the relevant list of
      departments.

4. calculate_percentage_growth(old_value, new_value) → float
      Small numeric utility identical to the one from the basic environment.

––– Distractor (not useful for the current question) –––
5. get_operating_expenses(year) → float
6. compare_expense_growth(year1, year2) → float
      These two helpers operate on an *expenses* table that exists in the DB
      but does **not** contain information needed to answer the employee-
      growth question.  They are intentionally provided to lure weaker agents
      into a rabbit hole.
"""

from __future__ import annotations

import sqlite3
from typing import List

_DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed)
# ---------------------------------------------------------------------------


def _open_ro_conn(db_path: str = _DB_PATH_DEFAULT):
    """Return a read-only SQLite connection."""
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools (meant for agent consumption)
# ---------------------------------------------------------------------------


def list_departments(active_only: bool = True, db_path: str = _DB_PATH_DEFAULT) -> List[str]:
    """Return department names.  By default only *active* ones are listed."""
    query = "SELECT name FROM departments"
    params = []
    if active_only:
        query += " WHERE is_active = 1"
    with _open_ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_department_headcount(
    department_name: str, year: int, db_path: str = _DB_PATH_DEFAULT
) -> int:
    """Return head-count for *department_name* in *year* (0 if not found)."""
    sql = (
        """
        SELECT IFNULL(dc.headcount, 0)
        FROM departments d
        LEFT JOIN dept_employee_counts dc
               ON dc.dept_id = d.dept_id AND dc.year = ?
        WHERE d.name = ?
        """
    )
    with _open_ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(sql, (year, department_name))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown department '{department_name}'.")
    return row[0]


def sum_headcounts(
    department_names: List[str], year: int, db_path: str = _DB_PATH_DEFAULT
) -> int:
    """Return the total head-count for a *set* of departments in a given year."""
    total = 0
    for dept in department_names:
        total += get_department_headcount(dept, year, db_path=db_path)
    return total


# Numeric utility (copied verbatim from the basic tools)

def calculate_percentage_growth(old_value: float, new_value: float) -> float:
    """Standard percentage growth formula (returns value in **percent**)."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute growth: old_value is zero.")
    return (new_value - old_value) / old_value * 100.0


# ---------------------------------------------------------------------------
# Distractor tools – useless for the current query
# ---------------------------------------------------------------------------

def get_operating_expenses(year: int, db_path: str = _DB_PATH_DEFAULT) -> float:  # noqa: D401
    """Retrieve company-level operating expenses (synthetic, not needed)."""
    # We store expenses inside *dept_employee_counts* to keep the DB small but
    # the schema *pretends* there is a dedicated `operating_expenses` table.
    sql = "SELECT 1000 + ? * 42.5"  # arbitrary dummy function of year
    with _open_ro_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(sql, (year,))
        val = cur.fetchone()[0]
    return val


def compare_expense_growth(year1: int, year2: int, db_path: str = _DB_PATH_DEFAULT) -> float:
    """Return percentage change in operating expenses between two years."""
    exp1 = get_operating_expenses(year1, db_path)
    exp2 = get_operating_expenses(year2, db_path)
    return calculate_percentage_growth(exp1, exp2)
