from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions defined in ``tools_augmented.py``
via the @_make_tool decorator so that *smolagents* can call them.  The
``agent_runner.py`` script simply does

    from tool_proxy import TOOLS

and passes this list to the ``ToolCallingAgent``; therefore **all we need to
export is the list named ``TOOLS`` that contains the wrapped callables.**

The wrappers merely forward the call to the underlying library function but
add the docstring metadata that *smolagents* uses to auto-generate a JSON
schema for each tool.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain logic – raw functions that touch the SQLite database live here
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    list_years_with_deployments_for_region,
    get_ships_deployed,
    get_ship_berth_capacity,
    calculate_percentage_increase,
)

###############################################################################
# Thin wrappers that turn the raw helpers into LLM-callable *tools*
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return **all** geographic regions stored in the finance database.

    Args:
        None
    Returns:
        A list of region names ordered alphabetically.
    """

    return list_regions()


@_make_tool
def list_years_with_deployments_for_region_tool(region: str) -> List[int]:
    """Return the years in which *region* had at least one ship deployment.

    Args:
        region: The exact region name (e.g., "Europe").
    Returns:
        A sorted list of distinct calendar years, e.g. ``[2007, 2008, 2011]``.
    """

    return list_years_with_deployments_for_region(region)


@_make_tool
def get_ships_deployed_tool(region: str, year: int) -> List[str]:
    """List all ships that sailed in *region* during *year*.

    Args:
        region: Geographic region returned by ``list_regions_tool``.
        year:   Four-digit calendar year (e.g., 2011).
    Returns:
        A list of ship names.  The list may be empty if no deployments exist.
    """

    return get_ships_deployed(region, year)


@_make_tool
def get_ship_berth_capacity_tool(ship_name: str) -> int:
    """Return the static design berth capacity of *ship_name*.

    Args:
        ship_name: Exact name of the ship (case-sensitive).
    Returns:
        Integer berth capacity.  Raises ``ValueError`` if the ship is unknown.
    """

    return get_ship_berth_capacity(ship_name)


@_make_tool
def calculate_percentage_increase_tool(initial_value: int, final_value: int) -> int:
    """Calculate the percentage increase from *initial_value* to *final_value*.

    Args:
        initial_value: Starting numeric value (must be non-zero).
        final_value:   Ending numeric value.
    Returns:
        The rounded percentage increase as an integer (e.g., 55 for 55 %).
    """

    return calculate_percentage_increase(initial_value, final_value)


###############################################################################
# Public export expected by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_regions_tool,
    list_years_with_deployments_for_region_tool,
    get_ships_deployed_tool,
    get_ship_berth_capacity_tool,
    calculate_percentage_increase_tool,
]
