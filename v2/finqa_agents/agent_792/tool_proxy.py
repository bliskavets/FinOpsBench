from __future__ import annotations

"""tool_proxy.py

This module exposes the exact same high-level helper functions that live in
*tools_augmented.py* but wrapped with the `@tool` decorator from the
*smolagents* package so that a `ToolCallingAgent` can invoke them.  The
public variable `TOOLS` – a list with the decorated callables – is imported by
*agent_runner.py* at runtime.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific primitives (the real logic lives in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_properties_for_accounting_classification,
    list_buildings_for_property,
    get_square_footage_for_building,
    list_all_classifications,
    get_property_location,
    get_total_square_footage_for_classification,
)

# ---------------------------------------------------------------------------
# Thin wrappers – each includes a proper docstring so smolagents can derive a
# JSON schema for the arguments / return value.
# ---------------------------------------------------------------------------


@_make_tool
def get_properties_for_accounting_classification_tool(classification_name: str) -> List[str]:
    """Return property names belonging to a given accounting classification.

    Args:
        classification_name: Accounting classification to query (e.g., "SG&A").

    Returns:
        A list with the names of properties that fall under *classification_name*.
    """

    return get_properties_for_accounting_classification(classification_name)


@_make_tool
def list_buildings_for_property_tool(property_name: str) -> List[str]:
    """List all building labels for the supplied property.

    Args:
        property_name: Name of the property (case-insensitive).

    Returns:
        An alphabetically-sorted list of building labels belonging to
        *property_name*.
    """

    return list_buildings_for_property(property_name)


@_make_tool
def get_square_footage_for_building_tool(property_name: str, building_label: str) -> int:
    """Fetch square footage for a single building.

    Args:
        property_name: Name of the parent property (case-insensitive).
        building_label: Building label to look up (case-insensitive).

    Returns:
        The square footage (integer) of the (*property_name*, *building_label*)
        building.
    """

    return get_square_footage_for_building(property_name, building_label)


# ---------------------------------------------------------------------------
# Auxiliary / distraction tools – not required for the optimal plan but
# offered to the agent for completeness.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_classifications_tool() -> List[str]:
    """Return all accounting classifications present in the database.

    Returns:
        A list of accounting classification names (e.g., "SG&A").
    """

    return list_all_classifications()


@_make_tool
def get_property_location_tool(property_name: str) -> str:
    """Return the location string for a given property.

    Args:
        property_name: Name of the property whose location is requested.

    Returns:
        A string such as "Brentwood, Tennessee" describing the property's
        location.
    """

    return get_property_location(property_name)


@_make_tool
def get_total_square_footage_for_classification_tool(classification_name: str) -> int:
    """Return total square footage aggregated for the supplied classification.

    Args:
        classification_name: Accounting classification to aggregate (e.g., "SG&A").

    Returns:
        Total square footage (integer) across **all** properties that fall
        under *classification_name*.
    """

    return get_total_square_footage_for_classification(classification_name)

# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_properties_for_accounting_classification_tool,
    list_buildings_for_property_tool,
    get_square_footage_for_building_tool,
    list_all_classifications_tool,
    get_property_location_tool,
    get_total_square_footage_for_classification_tool,
]
