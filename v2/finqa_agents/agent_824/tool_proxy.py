from __future__ import annotations
"""tool_proxy.py – Adapter that exposes the domain helpers as *smolagents* tools.

This module simply wraps the business-logic helpers located in
`tools_augmented.py` with the `@tool` decorator expected by the
HuggingFace **smolagents** runtime.  The wrapped callables are then
exported via the public variable `TOOLS`, which is imported by
`agent_runner.py`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_departments,
    get_department_headcount,
    sum_headcounts,
    calculate_percentage_growth,
    get_operating_expenses,   # distractor
    compare_expense_growth,   # distractor
)

###############################################################################
# 1️⃣  Thin wrappers around the underlying helper functions                    #
###############################################################################


@_make_tool
def list_departments_tool(active_only: bool = True) -> List[str]:
    """Return company department names.

    Args:
        active_only: When *True* (default) only departments flagged as active
            in the database (``is_active = 1``) are returned.  When *False*
            the list also contains departments that have been closed.

    Returns:
        A list of department names (strings).
    """

    return list_departments(active_only=active_only)


@_make_tool
def get_department_headcount_tool(department_name: str, year: int) -> int:  # noqa: D401
    """Retrieve the employee head-count for a single department and fiscal year.

    Args:
        department_name: Exact name of the department (case-sensitive).
        year: Fiscal year for which the head-count is requested.

    Returns:
        Number of employees (integer).  If no record exists the value is *0*.
    """

    return get_department_headcount(department_name, year)


@_make_tool
def sum_headcounts_tool(department_names: List[str], year: int) -> int:  # noqa: D401
    """Sum the head-counts for several departments in a given year.

    Args:
        department_names: List of department names to include in the total.
        year: Fiscal year of interest.

    Returns:
        Total number of employees across the supplied departments.
    """

    return sum_headcounts(department_names, year)


@_make_tool
def calculate_percentage_growth_tool(old_value: float, new_value: float) -> float:
    """Calculate percentage growth from *old_value* to *new_value*.

    Args:
        old_value: Baseline value.
        new_value: Value in the comparison period.

    Returns:
        Growth expressed as a percentage (e.g., ``2.3`` meaning **2.3%**).
    """

    return calculate_percentage_growth(old_value, new_value)

# ---------------------------------------------------------------------------
# Distractor helpers – they are not required for the optimal answer but are
# included for completeness so that the tool-surface mirrors tools_augmented.py
# ---------------------------------------------------------------------------


@_make_tool
def get_operating_expenses_tool(year: int) -> float:  # noqa: D401
    """Fetch operating expenses for a given *year*.

    Args:
        year: Fiscal period for which to return operating expenses.

    Returns:
        Operating expenses expressed in synthetic monetary units (float).
    """

    return get_operating_expenses(year)


@_make_tool
def compare_expense_growth_tool(year1: int, year2: int) -> float:  # noqa: D401
    """Return percentage change in operating expenses between two years.

    Args:
        year1: Base year (older period).
        year2: Comparison year (newer period).

    Returns:
        Growth in operating expenses expressed as a percentage (float).
    """

    return compare_expense_growth(year1, year2)

###############################################################################
# 2️⃣  Public list consumed by `agent_runner.py`                               #
###############################################################################

TOOLS = [
    list_departments_tool,
    get_department_headcount_tool,
    sum_headcounts_tool,
    calculate_percentage_growth_tool,
    get_operating_expenses_tool,   # distractor
    compare_expense_growth_tool,   # distractor
]
