from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A *smolagents* compatible adapter that exposes the domain-specific helper
functions defined in *tools_augmented.py* as callable Tools.  The agent
runner will import the list named ``TOOLS`` from this module and feed it to
``smolagents.ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_snapshot_dates,
    get_year_end_snapshot_date,
    get_snapshot_count,
    calculate_percentage_change,
    list_employees,
    get_employee_name,
    get_total_granted_for_employee,
    get_total_vested_for_employee,
)

###############################################################################
# Core tools required to answer the RSU percentage-change question
###############################################################################

@_make_tool
def list_snapshot_dates_tool() -> List[str]:
    """Return every date for which a company-wide non-vested-RSU snapshot exists.

    Returns:
        list[str]: ISO formatted (YYYY-MM-DD) snapshot dates ordered
        chronologically.
    """

    return list_snapshot_dates()


@_make_tool
def get_year_end_snapshot_date_tool(year: int) -> str:  # noqa: D401
    """Return the 31-December snapshot date associated with *year*.

    Args:
        year (int): Calendar year, e.g. ``2012``.

    Returns:
        str: Exact date string ``"YYYY-12-31"`` if present, otherwise the
        underlying helper raises ``ValueError``.
    """

    return get_year_end_snapshot_date(year)


@_make_tool
def get_snapshot_count_tool(snapshot_date: str) -> int:
    """Return the number of non-vested RSUs outstanding on *snapshot_date*.

    Args:
        snapshot_date (str): ISO date string (YYYY-MM-DD).

    Returns:
        int: Count of non-vested RSUs (expressed in *thousands*).
    """

    return get_snapshot_count(snapshot_date)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Starting numeric value.
        new_value (float): Subsequent numeric value.

    Returns:
        float: Percentage change (positive for increase, negative for
        decrease).
    """

    return calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / decoy tools (not strictly needed but available to the agent)
###############################################################################

@_make_tool
def list_employees_tool() -> List[int]:
    """Return a list of all employee IDs present in the synthetic database.

    Returns:
        list[int]: Employee identifiers.
    """

    return list_employees()


@_make_tool
def get_employee_name_tool(employee_id: int) -> str:
    """Return the full name of the employee specified by *employee_id*.

    Args:
        employee_id (int): Unique employee identifier.

    Returns:
        str: Employee's full name.
    """

    return get_employee_name(employee_id)


@_make_tool
def get_total_granted_for_employee_tool(employee_id: int) -> int:
    """Return the total RSUs (in thousands) ever granted to an employee.

    Args:
        employee_id (int): Unique employee identifier.

    Returns:
        int: Quantity of RSUs granted to the employee (thousands).
    """

    return get_total_granted_for_employee(employee_id)


@_make_tool
def get_total_vested_for_employee_tool(employee_id: int) -> int:
    """Return the total RSUs (in thousands) that have vested for an employee.

    Args:
        employee_id (int): Unique employee identifier.

    Returns:
        int: Quantity of RSUs vested for the employee (thousands).
    """

    return get_total_vested_for_employee(employee_id)

###############################################################################
# Aggregate the exposed tool functions in the order expected by agent_runner
###############################################################################

TOOLS = [
    list_snapshot_dates_tool,
    get_year_end_snapshot_date_tool,
    get_snapshot_count_tool,
    calculate_percentage_change_tool,
    # decoys
    list_employees_tool,
    get_employee_name_tool,
    get_total_granted_for_employee_tool,
    get_total_vested_for_employee_tool,
]
