from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------------
Glue-layer that exposes the helper functions in *tools_augmented.py* as
*smolagents*-compatible tool objects so that they can be consumed by the generic
`agent_runner.py` script shipped with this synthetic environment.

The pattern follows the positive example given in the instructions:
    1.  Import the **domain** helpers (pure Python functions that actually do
        the work).
    2.  Decorate thin wrapper functions with `@_make_tool` so that
        *smolagents* can automatically generate the JSON schema required for
        tool calling.
    3.  Collect all wrapper objects into a list named **TOOLS** – this is what
        `agent_runner.py` imports.
-------------------------------------------------------------------------------
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (the real logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_distribution_types,
    find_services_by_distribution,
    get_service_name,
    get_latest_subscribers,
    get_regions_for_service,
    sum_subscribers,
)

###############################################################################
# Tool wrappers (decorated) – each contains a complete Google-style docstring
# so that `smolagents` can auto-derive the JSON schema for the function.
###############################################################################


@_make_tool
def list_distribution_types_tool() -> List[str]:
    """Return all distribution categories present in the synthetic DB.

    Useful as a discovery mechanism to find valid input values for the
    *distribution_type* argument that other tools accept (e.g. "pay", "fta").

    Returns:
        List[str]: A list of distribution category names.
    """

    return list_distribution_types()


@_make_tool
def find_services_by_distribution_tool(distribution_type: str) -> List[int]:
    """Return *service IDs* for channels that match the given distribution.

    Args:
        distribution_type: Distribution category to filter by – for example
            "pay", "fta", or "broadcast".  The comparison is case-insensitive.

    Returns:
        List[int]: Internal IDs of the matching services (may be empty).
    """

    return find_services_by_distribution(distribution_type)


@_make_tool
def get_service_name_tool(service_id: int) -> str:
    """Convert an internal service ID to its human-readable channel name.

    Args:
        service_id: The numeric identifier of the service.

    Returns:
        str: The exact name of the television service (e.g. "Dkiss").
    """

    return get_service_name(service_id)


@_make_tool
def get_latest_subscribers_tool(service_id: int) -> int:
    """Return the most recent subscriber / viewer metric for a service.

    Args:
        service_id: The numeric identifier of the service.

    Returns:
        int: Subscribers or viewers **in millions** for the latest reporting
            date available in the database.
    """

    return get_latest_subscribers(service_id)


@_make_tool
def get_regions_for_service_tool(service_id: int) -> List[str]:
    """List the geographical regions linked to a service (mostly a decoy).

    Args:
        service_id: The numeric identifier of the service.

    Returns:
        List[str]: Zero or more region names where the service is carried.
    """

    return get_regions_for_service(service_id)


@_make_tool
def sum_subscribers_tool(service_ids: List[int]) -> int:
    """Aggregate the latest subscriber counts for a list of services.

    Args:
        service_ids: A list of numeric service identifiers whose subscriber
            metrics should be summed.

    Returns:
        int: Combined subscribers / viewers **in millions** for all provided
            services.
    """

    return sum_subscribers(service_ids)


# ---------------------------------------------------------------------------
# Public registry consumed by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    list_distribution_types_tool,
    find_services_by_distribution_tool,
    get_service_name_tool,
    get_latest_subscribers_tool,
    get_regions_for_service_tool,  # included although not required for answer
    sum_subscribers_tool,
]
