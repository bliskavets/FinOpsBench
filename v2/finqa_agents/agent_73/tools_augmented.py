import os
import sqlite3
from typing import List, Optional, Tuple

"""
A richer collection of *abstractions* (“tools”) built on top of the **augmented**
synthetic SQLite database produced by *synthetic_db_generator_augmented.py*.

The design goal is to make the retrieval path toward the correct answer span
several hops.  *Identifiers* (company_id, union_id …) act as intermediate
handles that callers have to obtain first before they can fetch the final
figures.

Nothing here exposes raw SQL – agents only interact with clearly-named Python
functions.

Environment variable ``DB_PATH`` can be used to point to the database file,
otherwise the default name ``synthetic_finance.db`` (created by the generator)
is assumed.
"""

_DB_PATH: str = os.getenv("DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite DB."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Did you run the generator?"
        )
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Company-level utilities
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the names of all companies present in the DB (alphabetical)."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name")
        return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str) -> int:
    """Return the *company_id* for *company_name* (case-insensitive).

    Raises ValueError if the company cannot be found.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT company_id FROM companies WHERE lower(name) = lower(?) LIMIT 1",
            (company_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Company '{company_name}' does not exist in the database.")
        return int(row[0])


def list_snapshot_dates(company_id: int) -> List[str]:
    """Return a list of *snapshot_date*s for which company-level headcount exists."""
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT snapshot_date FROM company_employee_snapshot WHERE company_id = ? "
            "ORDER BY snapshot_date",
            (company_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_total_employees(company_id: int, snapshot_date: str) -> int:
    """Return total employees for company at a given *snapshot_date*.

    Raises ValueError if no snapshot exists.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT total_employees FROM company_employee_snapshot "
            "WHERE company_id = ? AND snapshot_date = ? LIMIT 1",
            (company_id, snapshot_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No total-employee snapshot found for company_id={company_id} on {snapshot_date}."
            )
        return int(row[0])


# ---------------------------------------------------------------------------
# Union-level utilities
# ---------------------------------------------------------------------------

def list_unions(company_id: int) -> List[str]:
    """Return the *names* of unions that have any relationship with the company."""
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT DISTINCT u.name FROM unions u "
            "JOIN union_contracts uc ON uc.union_id = u.union_id "
            "WHERE uc.company_id = ? ORDER BY u.name",
            (company_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_union_id(union_name: str) -> int:
    """Return the *union_id* for *union_name* (case-insensitive)."""
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT union_id FROM unions WHERE lower(name) = lower(?) LIMIT 1",
            (union_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Union '{union_name}' not found in the database.")
        return int(row[0])


def get_union_employee_count(company_id: int, union_id: int, snapshot_date: str) -> int:
    """Return the head-count of *union_id* at *company_id* on *snapshot_date*.

    Raises ValueError if no data is available.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT employees FROM union_employee_snapshot "
            "WHERE company_id = ? AND union_id = ? AND snapshot_date = ? LIMIT 1",
            (company_id, union_id, snapshot_date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                "No union-employee snapshot matches the provided parameters "
                f"(company_id={company_id}, union_id={union_id}, date={snapshot_date})."
            )
        return int(row[0])


# ---------------------------------------------------------------------------
# Some *decoy* / potentially misleading helpers (noise)
# ---------------------------------------------------------------------------

def list_departments(company_id: int) -> List[str]:
    """Return names of departments for a company (irrelevant for main task)."""
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT dept_name FROM departments WHERE company_id = ? ORDER BY dept_name",
            (company_id,),
        )
        return [row[0] for row in cur.fetchall()]


def get_department_employee_count(company_id: int, dept_name: str, snapshot_date: str) -> Optional[int]:
    """Return employee count for *dept_name* at specified date or *None* if absent.

    Solely exists to add extra branches the agent could waste effort on.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT dhs.employees FROM department_headcount_snapshot dhs "
            "JOIN departments d ON d.dept_id = dhs.dept_id "
            "WHERE d.company_id = ? AND d.dept_name = ? AND dhs.snapshot_date = ? LIMIT 1",
            (company_id, dept_name, snapshot_date),
        )
        row = cur.fetchone()
        return None if row is None else int(row[0])