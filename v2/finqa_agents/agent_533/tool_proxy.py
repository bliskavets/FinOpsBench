from __future__ import annotations

"""Tool-proxy module that re-exports the underlying domain functions as
smolagents-compatible tools.

The *agent_runner.py* script imports the symbol ``TOOLS`` from this file and
passes it to ``smolagents.ToolCallingAgent``.  Each element of ``TOOLS`` **must
be** a callable decorated with ``@smolagents.tools.tool`` so that the agent can
invoke it via the OpenAI Tool Calling API.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_years_with_allowance_type,
    get_total_allowance_for_year_and_type,
    list_projects_for_year_and_type,
    get_allowance_for_project,
)

# ---------------------------------------------------------------------------
# Thin wrappers – they *must* include full docstrings with an "Args:" section
# so that smolagents can derive the JSON schema for tool calling.
# ---------------------------------------------------------------------------


@_make_tool
def get_years_with_allowance_type_tool(allowance_type_name: str) -> List[int]:
    """Return all fiscal years that include at least one entry for a given
    allowance type.

    Args:
        allowance_type_name: Name of the allowance category (e.g. "borrowed").

    Returns:
        A list of fiscal years sorted from newest to oldest.
    """
    return get_years_with_allowance_type(allowance_type_name)


@_make_tool
def get_total_allowance_for_year_and_type_tool(year: int, allowance_type_name: str) -> int:
    """Return the *aggregate* allowance amount for the specified year & type.

    Args:
        year: Fiscal year (for example **2018**).
        allowance_type_name: Allowance category (for example "borrowed").

    Returns:
        The total dollar amount (integer) aggregated across all projects for
        the given (year, type) pair.  If no data exist, 0 is returned.
    """
    return get_total_allowance_for_year_and_type(year, allowance_type_name)


@_make_tool
def list_projects_for_year_and_type_tool(year: int, allowance_type_name: str) -> List[str]:
    """List the projects that recorded the specified allowance type in a year.

    Args:
        year: Fiscal year to inspect.
        allowance_type_name: Allowance category name.

    Returns:
        A list of project names (strings) ordered alphabetically.
    """
    return list_projects_for_year_and_type(year, allowance_type_name)


@_make_tool
def get_allowance_for_project_tool(year: int, project_name: str, allowance_type_name: str) -> int:
    """Retrieve the allowance amount for a single (project, year, type).

    Args:
        year: Fiscal year (e.g. 2017).
        project_name: Name of the construction project.
        allowance_type_name: Allowance category (e.g. "borrowed").

    Returns:
        The dollar amount (int) for that specific record, or 0 if the record
        is absent.
    """
    return get_allowance_for_project(year, project_name, allowance_type_name)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_years_with_allowance_type_tool,
    get_total_allowance_for_year_and_type_tool,
    list_projects_for_year_and_type_tool,
    get_allowance_for_project_tool,
]
