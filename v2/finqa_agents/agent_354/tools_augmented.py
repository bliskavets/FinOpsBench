import sqlite3
from statistics import mean
from typing import List, Tuple

"""
Augmented toolset for interacting with the synthetic finance database that was
created by `synthetic_db_generator_augmented.py`.

Every public function below is meant to be exposed to the LLM agent as a tool.
To make the environment harder, a handful of distracting / irrelevant tools are
added alongside the handful that are strictly necessary to solve the task.
"""

_DB_PATH = "synthetic_finance.db"  # default database file name used by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools – the agent never sees these names)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> any:
    """Run a read-only query that should return exactly one row/column."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No data returned for query that expected exactly one row")
    return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query that returns all rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Core tools that are actually helpful for the task
# ---------------------------------------------------------------------------

def find_plan_id_by_name(plan_name: str) -> int:
    """Return the numeric ID of a retirement plan given its name (exact match, case-insensitive)."""
    plan_id = _fetch_one(
        "SELECT id FROM plans WHERE lower(plan_name) = lower(?)", (plan_name,)
    )
    return int(plan_id)


def list_contribution_years_for_plan(plan_id: int, contribution_type: str = "company_match") -> List[int]:
    """Return a sorted list of years for which a given contribution_type exists for the plan."""
    rows = _fetch_all(
        """
        SELECT DISTINCT contribution_year
        FROM contribution_entries
        WHERE plan_id = ? AND lower(contribution_type) = lower(?)
        ORDER BY contribution_year
        """,
        (plan_id, contribution_type),
    )
    return [r[0] for r in rows]


def get_contribution_amount_cents(plan_id: int, year: int, contribution_type: str = "company_match") -> int:
    """Return the amount (in integer cents) for the specified contribution entry."""
    cents = _fetch_one(
        """
        SELECT amount_cents
        FROM contribution_entries
        WHERE plan_id = ? AND contribution_year = ? AND lower(contribution_type) = lower(?)
        """,
        (plan_id, year, contribution_type),
    )
    return int(cents)


def convert_cents_to_dollars(amount_cents: int) -> float:
    """Helper tool: convert an integer amount expressed in cents to dollars (float)."""
    return float(amount_cents) / 100.0


def calculate_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of a list of numeric values. Raises on empty list."""
    if not numbers:
        raise ValueError("calculate_average received an empty list")
    return float(mean(numbers))

# ---------------------------------------------------------------------------
# Distractor / auxiliary tools (not needed for the answer but available)
# ---------------------------------------------------------------------------

def get_employee_salary_cents(employee_id: int, year: int) -> int:
    """Return the salary (in cents) for a given employee & year (irrelevant to the main task)."""
    return int(
        _fetch_one(
            "SELECT salary_cents FROM salaries WHERE employee_id = ? AND year = ?",
            (employee_id, year),
        )
    )


def read_financial_note(year: int) -> str:
    """Return the text of a narrative financial note for a particular year (irrelevant)."""
    return _fetch_one(
        "SELECT note_text FROM financial_notes WHERE note_year = ?", (year,)
    )
