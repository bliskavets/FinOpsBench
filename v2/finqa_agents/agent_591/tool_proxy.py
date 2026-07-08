from __future__ import annotations

"""tool_proxy.py
Expose the *exact* same public helpers contained in `tools_augmented.py` as
smolagents-compatible Tool objects so that `agent_runner.py` can import the
`TOOLS` collection and pass them straight to a `ToolCallingAgent`.

Each thin wrapper below simply forwards the call to the underlying helper but
is decorated with `@_make_tool` (aliased from `smolagents.tools.tool`) which
turns the regular Python function into a *Tool* object understood by the
smolagents runtime.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain logic – import the *real* helper functions -------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_events_for_year as _list_events_for_year,
    get_projects_by_event as _get_projects_by_event,
    get_projects_acquired_or_commenced as _get_projects_acquired_or_commenced,
    get_project_capacity as _get_project_capacity,
    get_project_country as _get_project_country,
    get_total_capacity as _get_total_capacity,
)

# ---------------------------------------------------------------------------
# Lightweight wrappers decorated with @tool ---------------------------------
# ---------------------------------------------------------------------------


@_make_tool
def list_events_for_year_tool(year: int) -> List[Tuple[str, str]]:
    """Return every project event that occurred in *year*.

    Args:
        year: Calendar year of interest (e.g., ``2010``).

    Returns:
        A list of ``(project_name, event_type)`` tuples for that year.
    """

    return _list_events_for_year(year)


@_make_tool
def get_projects_by_event_tool(event_type: str, year: int) -> List[str]:
    """List projects that had a specific ``event_type`` in ``year``.

    Args:
        event_type: Event type to look for (e.g., ``"acquired"``).
        year: Calendar year to filter on.

    Returns:
        A list of project names matching the criteria.
    """

    return _get_projects_by_event(event_type, year)


@_make_tool
def get_projects_acquired_or_commenced_tool(year: int) -> List[str]:
    """Return projects that were **acquired** *or* **commenced operations** in *year*.

    Args:
        year: Calendar year (e.g., 2010).

    Returns:
        List of project names satisfying the condition.
    """

    return _get_projects_acquired_or_commenced(year)


@_make_tool
def get_project_capacity_tool(project_name: str, record_year: Optional[int] = None) -> int:
    """Return the gross capacity (MW) for ``project_name``.

    Args:
        project_name: Name of the project (case-insensitive).
        record_year: Exact year of the capacity record.  If *None*, the most
            recent value that is not in the future is returned.

    Returns:
        Capacity in megawatts as an integer.
    """

    return _get_project_capacity(project_name, record_year)


@_make_tool
def get_project_country_tool(project_name: str) -> str:
    """Return the country where ``project_name`` is located.

    Args:
        project_name: Name of the project.

    Returns:
        Country string (e.g., ``"united kingdom"``).
    """

    return _get_project_country(project_name)


@_make_tool
def get_total_capacity_tool(project_names: List[str], record_year: Optional[int] = None) -> int:
    """Sum the capacities (MW) of multiple projects.

    Args:
        project_names: List of project names.
        record_year: Optional year to fetch capacity records for.

    Returns:
        Total capacity in megawatts.
    """

    return _get_total_capacity(project_names, record_year)

# ---------------------------------------------------------------------------
# The list collected by agent_runner.py -------------------------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_events_for_year_tool,
    get_projects_by_event_tool,
    get_projects_acquired_or_commenced_tool,
    get_project_capacity_tool,
    get_project_country_tool,
    get_total_capacity_tool,
]
