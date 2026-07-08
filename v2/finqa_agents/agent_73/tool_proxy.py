from __future__ import annotations

"""
tool_proxy.py
-------------
A thin *adapter* layer that exposes every helper function from
`tools_augmented.py` as a *smolagents* **Tool** so that the
`ToolCallingAgent` used in `agent_runner.py` can invoke them.

Each wrapper:
• Calls the underlying helper 1-for-1 (no extra logic)
• Has a fully-specified Google-style docstring because *smolagents* parses
  these docstrings to construct an OpenAI-function JSON schema.  Therefore
  every argument **must** be documented, otherwise an exception is raised at
  import time (which is what happened in the traceback shown in the prompt).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (speak to the SQLite database)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    get_company_id as _get_company_id,
    list_snapshot_dates as _list_snapshot_dates,
    get_total_employees as _get_total_employees,
    list_unions as _list_unions,
    get_union_id as _get_union_id,
    get_union_employee_count as _get_union_employee_count,
    list_departments as _list_departments,
    get_department_employee_count as _get_department_employee_count,
)

# ---------------------------------------------------------------------------
# Public tool wrappers – **docstrings include explicit Args/Returns**
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return *all* company names stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list of company names.
    """

    return _list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:  # noqa: N802 – suffix mandated by smolagents
    """Translate a company name to its internal numeric identifier.

    Args:
        company_name (str): Human-readable company name (case-insensitive).

    Returns:
        int: Corresponding `company_id` used internally by the DB.
    """

    return _get_company_id(company_name)


@_make_tool
def list_snapshot_dates_tool(company_id: int) -> List[str]:
    """List every date for which an *overall* head-count snapshot exists.

    Args:
        company_id (int): Numeric ID obtained from ``get_company_id_tool``.

    Returns:
        List[str]: ISO-8601 dates (``YYYY-MM-DD``) in ascending order.
    """

    return _list_snapshot_dates(company_id)


@_make_tool
def get_total_employees_tool(company_id: int, snapshot_date: str) -> int:
    """Return the total number of employees for a company on a given date.

    Args:
        company_id (int): Internal company identifier.
        snapshot_date (str): Date of interest in ISO format (``YYYY-MM-DD``).

    Returns:
        int: Employee head-count for the company on ``snapshot_date``.
    """

    return _get_total_employees(company_id, snapshot_date)


@_make_tool
def list_unions_tool(company_id: int) -> List[str]:
    """Return the names of labour unions that have any relationship with a company.

    Args:
        company_id (int): Internal company identifier.

    Returns:
        List[str]: Alphabetically-sorted union names.
    """

    return _list_unions(company_id)


@_make_tool
def get_union_id_tool(union_name: str) -> int:
    """Translate a labour-union name to its internal numeric identifier.

    Args:
        union_name (str): Human-readable union name (case-insensitive).

    Returns:
        int: Internal `union_id` used by the DB.
    """

    return _get_union_id(union_name)


@_make_tool
def get_union_employee_count_tool(company_id: int, union_id: int, snapshot_date: str) -> int:
    """Return how many employees a union represents on a specific date.

    Args:
        company_id (int): Internal company identifier.
        union_id (int): Internal union identifier.
        snapshot_date (str): Date in ISO format (``YYYY-MM-DD``).

    Returns:
        int: Head-count represented by the union at the company on that date.
    """

    return _get_union_employee_count(company_id, union_id, snapshot_date)


# ---------------------------  Decoy / distraction tools  ---------------------------


@_make_tool
def list_departments_tool(company_id: int) -> List[str]:
    """Return the department names for the given company.

    Args:
        company_id (int): Internal company identifier.

    Returns:
        List[str]: Department names (may be empty).  These data are *not* required
        for the optimal solution—they merely add noise to the environment.
    """

    return _list_departments(company_id)


@_make_tool
def get_department_employee_count_tool(company_id: int, dept_name: str, snapshot_date: str) -> Optional[int]:
    """Return the employee count for a department on a given date.

    Args:
        company_id (int): Internal company identifier.
        dept_name (str): Department name as returned by ``list_departments_tool``.
        snapshot_date (str): Date in ISO format (``YYYY-MM-DD``).

    Returns:
        Optional[int]: Head-count for the department, or ``None`` if the
        specified combination has no snapshot.  This is a *distraction* tool.
    """

    return _get_department_employee_count(company_id, dept_name, snapshot_date)


# ---------------------------------------------------------------------------
# List of tool objects imported by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_snapshot_dates_tool,
    get_total_employees_tool,
    list_unions_tool,
    get_union_id_tool,
    get_union_employee_count_tool,
    list_departments_tool,              # noise / distraction
    get_department_employee_count_tool, # noise / distraction
]
