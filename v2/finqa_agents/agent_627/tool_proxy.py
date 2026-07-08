from __future__ import annotations

"""Proxy module that exposes the domain-specific utilities as *smolagents* tools.

The agent_runner.py script expects this module to define a list named
``TOOLS`` whose elements are *callable* functions decorated with
``@smolagents.tools.tool``.  Each function in ``TOOLS`` is a thin wrapper
around the real implementation that lives in ``tools_augmented.py``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business-logic functions imported from the synthetic toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_projects_with_capacity_event as _get_projects_with_capacity_event,
    get_project_capacity_for_year_event as _get_project_capacity_for_year_event,
    get_average_capacity_for_fuel as _get_average_capacity_for_fuel,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################


@_make_tool
def get_projects_with_capacity_event_tool(year: int, event_types: List[str]) -> List[str]:
    """Return the names of all projects that recorded one of the supplied
    ``event_types`` in the specified ``year``.

    Args:
        year: Calendar year to filter on (e.g., ``2010``).
        event_types: One or more event-type strings such as
            ``["acquired", "commercial_ops"]``.  Matching is
            case-insensitive.

    Returns:
        A list of project names that satisfy the criteria.
    """

    return _get_projects_with_capacity_event(year, event_types)


@_make_tool
def get_project_capacity_for_year_event_tool(project_name: str, year: int, event_types: List[str]) -> int:
    """Return the aggregated megawatt (MW) capacity for a *single* project that
    matches the given ``year`` / ``event_types`` combination.

    Args:
        project_name: Exact project name (case insensitive).
        year: Calendar year to examine.
        event_types: Event-type strings to include in the aggregation.

    Returns:
        Total MW capacity for the project under the specified conditions.
    """

    return _get_project_capacity_for_year_event(project_name, year, event_types)


@_make_tool
def get_average_capacity_for_fuel_tool(fuel_type: str, year: int = 2010) -> float:
    """Return the *average* capacity per event for the provided ``fuel_type`` in
    the specified ``year``.

    Args:
        fuel_type: Fuel category (e.g., ``"coal"``).
        year: Calendar year to evaluate; defaults to 2010.

    Returns:
        Average MW value (float) across matching events.
    """

    return _get_average_capacity_for_fuel(fuel_type, year)


###############################################################################
# Public list required by agent_runner.py                                     #
###############################################################################

TOOLS = [
    get_projects_with_capacity_event_tool,
    get_project_capacity_for_year_event_tool,
    get_average_capacity_for_fuel_tool,  # This tool is optional for the task
]
