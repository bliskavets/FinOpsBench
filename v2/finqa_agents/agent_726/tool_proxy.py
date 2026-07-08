from __future__ import annotations

"""
tool_proxy.py
================
A thin adapter layer that translates the low-level helper functions defined
in `tools_augmented.py` into *smolagents*-compatible **Tool** objects.  Each
wrapper hides implementation-specific parameters (e.g. `db_path`) so that the
LLM only sees the semantically relevant arguments.

The list `TOOLS` is what `agent_runner.py` imports and passes to the
`ToolCallingAgent`.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

import tools_augmented as _t

###############################################################################
#                               CORE TOOLS                                   #
###############################################################################

@_make_tool
def list_departments_tool() -> List[str]:
    """Return the names of all departments available in the cost database.

    Returns:
        A list of department names ordered alphabetically.
    """
    return _t.list_departments()


@_make_tool
def get_department_id_tool(name: str) -> int:
    """Translate a department *name* into its internal identifier.

    Args:
        name: Exact department name as provided by `list_departments_tool`.
    Returns:
        Integer primary-key ID of the department.
    """
    return _t.get_department_id(name)


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return all expense category labels present in the database.

    Returns:
        A list of category names such as "Total", "Travel", etc.
    """
    return _t.list_expense_categories()


@_make_tool
def get_category_id_tool(category: str) -> int:
    """Translate an expense *category* into its internal identifier.

    Args:
        category: Label exactly as returned by `list_expense_categories_tool`.
    Returns:
        Integer primary-key ID for the category.
    """
    return _t.get_category_id(category)


@_make_tool
def list_years_with_expense_tool(department_id: int, category_id: int) -> List[int]:
    """List fiscal years that contain expenses for the specified filters.

    Args:
        department_id: ID obtained via `get_department_id_tool`.
        category_id:   ID obtained via `get_category_id_tool`.
    Returns:
        Sorted list of fiscal years.
    """
    return _t.list_years_with_expense(department_id, category_id)


@_make_tool
def fetch_quarterly_expense_tool(
    year: int,
    quarter: int,
    department_id: int,
    category_id: int,
) -> float:
    """Fetch the quarterly expense amount (in millions USD).

    Args:
        year:          Fiscal year (e.g. 2013).
        quarter:       Quarter number (1-4).
        department_id: Department ID.
        category_id:   Category ID.
    Returns:
        Expense amount in millions of USD.
    """
    return _t.fetch_quarterly_expense(year, quarter, department_id, category_id)


@_make_tool
def sum_expense_for_year_tool(year: int, department_id: int, category_id: int) -> float:
    """Aggregate the four quarterly amounts into a yearly total.

    Args:
        year:          Fiscal year (e.g. 2012).
        department_id: Department ID.
        category_id:   Category ID.
    Returns:
        Year-total expense in millions of USD.
    """
    return _t.sum_expense_for_year(year, department_id, category_id)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute `(new - old) / old * 100` formatted with one decimal place.

    Args:
        old_value: Baseline value.
        new_value: New value.
    Returns:
        Percentage change string, e.g. "-18.3%".
    """
    return _t.compute_percentage_change(old_value, new_value)

###############################################################################
#                       SUPPLEMENTARY / DISTRACTION TOOLS                    #
###############################################################################

@_make_tool
def list_quarters_tool() -> List[int]:
    """Return `[1, 2, 3, 4]` – included mainly for completeness."""
    return _t.list_quarters()


@_make_tool
def fetch_department_total_all_years_tool(department_name: str) -> Dict[int, float]:
    """Return `{year: total_expense}` for *all* years for the given department.

    Args:
        department_name: Exact department name.
    Returns:
        Mapping of year → total expense (millions USD).
    """
    return _t.fetch_department_total_all_years(department_name)

###############################################################################
# Public export consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_departments_tool,
    get_department_id_tool,
    list_expense_categories_tool,
    get_category_id_tool,
    list_years_with_expense_tool,
    fetch_quarterly_expense_tool,
    sum_expense_for_year_tool,
    compute_percentage_change_tool,
    # supplementary
    list_quarters_tool,
    fetch_department_total_all_years_tool,
]
