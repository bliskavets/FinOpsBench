import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _fetchall(query: str, params: Tuple = ()):
    """Run *read-only* SQL and return rows.

    This utility purposefully opens and closes a fresh connection every call so
    that the tools are side-effect-free and stateless from the agent’s point of
    view.  SQLite’s connection overhead is negligible for the small synthetic
    dataset we generate.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


# ---------------------------------------------------------------------------
# TOOLS – these are the callables that the agent can invoke
# ---------------------------------------------------------------------------

def get_years_with_allowance_type(allowance_type_name: str) -> List[int]:
    """Return *distinct* fiscal years that contain at least one entry for the
    requested allowance type.  The list is sorted from newest to oldest.

    Example
    -------
    >>> get_years_with_allowance_type("borrowed")
    [2019, 2018, 2017, 2016]
    """
    rows = _fetchall(
        """
        SELECT fy.year
        FROM construction_allowances ca
        JOIN allowance_types at  ON at.id  = ca.allowance_type_id
        JOIN fiscal_years    fy  ON fy.id  = ca.fiscal_year_id
        WHERE at.name = ?
        GROUP BY fy.year
        ORDER BY fy.year DESC;
        """,
        (allowance_type_name,),
    )
    return [r[0] for r in rows]


def get_total_allowance_for_year_and_type(year: int, allowance_type_name: str) -> int:
    """Aggregate *across all projects* the allowance amount for the specified
    fiscal year and allowance category.  If the (year, type) pair has no data
    the function returns 0 so that callers can safely sum results.
    """
    rows = _fetchall(
        """
        SELECT SUM(ca.amount)
        FROM construction_allowances ca
        JOIN allowance_types at  ON at.id  = ca.allowance_type_id
        JOIN fiscal_years    fy  ON fy.id  = ca.fiscal_year_id
        WHERE at.name = ? AND fy.year = ?;
        """,
        (allowance_type_name, year),
    )
    total = rows[0][0]
    return int(total) if total is not None else 0


def list_projects_for_year_and_type(year: int, allowance_type_name: str) -> List[str]:
    """Return project names that booked the given allowance type in the
    specified fiscal year.  This tool is *not* strictly necessary to solve the
    task but may lure an agent into a more granular route (potential trap).
    """
    rows = _fetchall(
        """
        SELECT DISTINCT p.name
        FROM construction_allowances ca
        JOIN projects         p  ON p.id  = ca.project_id
        JOIN allowance_types  at ON at.id = ca.allowance_type_id
        JOIN fiscal_years     fy ON fy.id = ca.fiscal_year_id
        WHERE fy.year = ? AND at.name = ?
        ORDER BY p.name ASC;
        """,
        (year, allowance_type_name),
    )
    return [r[0] for r in rows]


def get_allowance_for_project(year: int, project_name: str, allowance_type_name: str) -> int:
    """Retrieve the specific allowance amount for a single project / year /
    type.  Provided mostly as a distraction – an agent that sums these one-by-
    one might double-count if not careful with the year filter.
    """
    rows = _fetchall(
        """
        SELECT ca.amount
        FROM construction_allowances ca
        JOIN projects         p  ON p.id  = ca.project_id
        JOIN allowance_types  at ON at.id = ca.allowance_type_id
        JOIN fiscal_years     fy ON fy.id = ca.fiscal_year_id
        WHERE fy.year = ? AND p.name = ? AND at.name = ?
        LIMIT 1;
        """,
        (year, project_name, allowance_type_name),
    )
    return rows[0][0] if rows else 0