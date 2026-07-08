import sqlite3
from pathlib import Path
from typing import List

# Path to the synthetic database that is generated in the previous step.
DB_PATH = Path("synthetic_finance.db")

# -----------------------------
# Internal DB helper (private)
# -----------------------------

def _run_query(query: str, params: tuple = ()):  # noqa: D401
    """Internal helper to run a read-only query against the DB and fetch all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# -----------------------------
# Public Tools (exposed to the agent)
# -----------------------------

def get_projects_acquired_in_year(year: int) -> List[str]:
    """Return a list of project names that were acquired or started commercial operations in the given year."""
    rows = _run_query(
        """
        SELECT project_name
        FROM projects
        WHERE acquisition_year = ?
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_project_gross_mw(project_name: str) -> int:
    """Return the gross MW capacity of a specific project (exact name match, case-insensitive)."""
    rows = _run_query(
        """
        SELECT gross_mw
        FROM projects
        WHERE lower(project_name) = lower(?)
        """,
        (project_name,),
    )
    if not rows:
        raise ValueError(f"Project '{project_name}' not found in database")
    # If multiple rows (shouldn't happen) take the first.
    return int(rows[0][0])


def get_project_location(project_name: str) -> str:
    """Return the geographic location (country/region) of a specific project."""
    rows = _run_query(
        """
        SELECT location
        FROM projects
        WHERE lower(project_name) = lower(?)
        """,
        (project_name,),
    )
    if not rows:
        raise ValueError(f"Project '{project_name}' not found in database")
    return rows[0][0]