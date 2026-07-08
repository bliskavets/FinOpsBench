import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _run_query(query: str, params: tuple = ()):  # internal helper
    """Execute read-only SQL query against the synthetic finance DB and return fetched rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


# --------------------------- PUBLIC TOOLS ---------------------------

def get_total_capacity_acquired_2010() -> int:
    """Return total generating capacity (in MW) for ALL projects that were either acquired or began commercial operations in 2010."""
    query = "SELECT SUM(gross_mw) FROM projects2010"
    (total,), = _run_query(query)
    return int(total)


def get_project_capacity(project_name: str) -> int:
    """Return the generating capacity (in MW) for a given project name (case-insensitive)."""
    query = "SELECT gross_mw FROM projects2010 WHERE LOWER(project_name)=LOWER(?) LIMIT 1"
    rows = _run_query(query, (project_name,))
    if not rows:
        raise ValueError(f"Unknown project: {project_name}")
    (mw,) = rows[0]
    return int(mw)


# Optional utility tool (may or may not be used by agents)

def list_all_projects() -> List[str]:
    """Return a list with the names of all projects in the 2010 portfolio."""
    query = "SELECT project_name FROM projects2010 ORDER BY project_name"
    rows = _run_query(query)
    return [name for (name,) in rows]


__all__ = [
    "get_total_capacity_acquired_2010",
    "get_project_capacity",
    "list_all_projects",
]