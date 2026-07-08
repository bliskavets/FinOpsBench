import sqlite3
from typing import List, Dict, Any

"""
Tools ➜ Augmented DB interface
==============================
Every function in this file is a *tool* that an agent is allowed to invoke.  **Direct SQL queries are forbidden for the
agent – these wrappers are the only approved surface.**  We purposefully expose several overlapping utilities so that a
model has to decide which ones to combine; some of them are red-herrings that, if used incorrectly, will lead to a wrong
answer (e.g. functions that ignore the fiscal year).
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a *row-dict* connection to the SQLite DB (read-only for callers)."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# ‣  Primary, relevant tools (needed for the optimal plan)
# ---------------------------------------------------------------------------

def list_executives_with_salary_for_year(year: int) -> List[str]:
    """Return the names of every executive that has a base-salary record for *year*."""
    conn = _get_connection()
    try:
        rows = conn.execute(
            """
            SELECT DISTINCT e.name
            FROM executives e
            JOIN salary_records s ON s.executive_id = e.id
            WHERE s.year = ?
            ORDER BY e.name COLLATE NOCASE
            """,
            (year,),
        ).fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_base_salary_for_executive_and_year(name: str, year: int) -> int:
    """
    Fetch the *exact* base-salary value for a given executive and fiscal year.

    Raises
    ------
    KeyError
        If the specified record does not exist.
    """
    conn = _get_connection()
    try:
        row = conn.execute(
            """
            SELECT s.salary
            FROM salary_records s
            JOIN executives e ON e.id = s.executive_id
            WHERE e.name = ? AND s.year = ?
            """,
            (name, year),
        ).fetchone()
        if row is None:
            raise KeyError(f"No salary found for executive='{name}' in year={year}.")
        return row[0]
    finally:
        conn.close()


def get_top_n_salaries_for_year(year: int, n: int) -> List[int]:
    """Return the *n* largest salaries (descending order) for the specified *year*."""
    if n <= 0:
        raise ValueError("n must be positive")
    conn = _get_connection()
    try:
        rows = conn.execute(
            """
            SELECT salary
            FROM salary_records
            WHERE year = ?
            ORDER BY salary DESC
            LIMIT ?
            """,
            (year, n),
        ).fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()

# Convenience wrappers on top of *get_top_n_salaries_for_year* ----------------

def get_highest_salary_for_year(year: int) -> int:
    """The single largest base salary recorded for *year*."""
    return get_top_n_salaries_for_year(year, 1)[0]


def get_second_highest_salary_for_year(year: int) -> int:
    """The *second* largest base salary recorded for *year*."""
    return get_top_n_salaries_for_year(year, 2)[1]

# ---------------------------------------------------------------------------
# ‣  Distractor / supplementary tools (NOT required for the minimal plan)
# ---------------------------------------------------------------------------

def list_all_executives() -> List[str]:
    """Return *every* executive name in the database (no year filtering)."""
    conn = _get_connection()
    try:
        rows = conn.execute("SELECT name FROM executives ORDER BY name COLLATE NOCASE").fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_highest_salary_overall() -> int:
    """Return the absolute highest salary in the entire salary_records table (any year)."""
    conn = _get_connection()
    try:
        row = conn.execute("SELECT MAX(salary) AS max_salary FROM salary_records").fetchone()
        return row[0]
    finally:
        conn.close()


def get_average_salary_for_year(year: int) -> float:
    """Return the arithmetic mean salary for *year*.  Mainly a distractor."""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT AVG(salary) AS avg_sal FROM salary_records WHERE year = ?", (year,)
        ).fetchone()
        return float(row[0]) if row[0] is not None else 0.0
    finally:
        conn.close()
