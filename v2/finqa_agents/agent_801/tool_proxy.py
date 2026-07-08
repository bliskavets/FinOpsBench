from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This file exposes *smolagents*–compatible wrappers around the helper
functions found in ``tools_augmented.py``.  The wrappers are built with the
``@tool`` (aliased here as ``_make_tool``) decorator so that an LLM agent can
discover their signatures automatically at run-time.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_locations,
    find_locations_by_city,
    get_location_details,
    list_facilities_for_location,
    list_measurement_types,
    get_net_square_footage,
    get_gross_square_footage,
    get_employee_count,
)

###############################################################################
# Core tools (required for solving the facilities-ratio question)
###############################################################################


@_make_tool
def list_all_locations_tool() -> List[int]:
    """Return **every** ``location_id`` present in the database."""

    return list_all_locations()


@_make_tool
def find_locations_by_city_tool(city: str) -> List[int]:
    """Resolve a city name (case-insensitive) into one or more ``location_id``
    integers.

    Args:
        city: City name, e.g. "alpharetta".
    Returns:
        A list of matching ``location_id`` values.
    """

    return find_locations_by_city(city)


@_make_tool
def get_location_details_tool(location_id: int) -> Dict[str, str]:
    """Return metadata (city, state, country) for a given location.

    Args:
        location_id: Identifier obtained from ``find_locations_by_city``.
    Returns:
        Dictionary with keys ``city``, ``state``, ``country``.
    """

    return get_location_details(location_id)


@_make_tool
def list_facilities_for_location_tool(location_id: int) -> List[int]:
    """List every facility that belongs to a location.

    Args:
        location_id: A valid location identifier.
    Returns:
        List of ``facility_id`` integers.
    """

    return list_facilities_for_location(location_id)


@_make_tool
def list_measurement_types_tool(
    facility_id: int, *, as_of_date: str = "2015-12-31"
) -> List[str]:
    """Enumerate the measurement types stored for a facility on a given date.

    Args:
        facility_id: Facility identifier.
        as_of_date: Snapshot date (default "2015-12-31").
    Returns:
        List of strings such as ``"net_sqft"`` or ``"gross_sqft"``.
    """

    return list_measurement_types(facility_id, as_of_date)


@_make_tool
def get_net_square_footage_tool(
    facility_id: int, *, as_of_date: str = "2015-12-31"
) -> float:
    """Retrieve the **net** square-footage for a facility on the given date.

    Args:
        facility_id: Facility identifier.
        as_of_date: Snapshot date (default "2015-12-31").
    Returns:
        Net square footage as a float.
    """

    return get_net_square_footage(facility_id, as_of_date)


@_make_tool
def get_gross_square_footage_tool(
    facility_id: int, *, as_of_date: str = "2015-12-31"
) -> float:
    """Retrieve the **gross** square-footage for a facility (often a distractor).

    Args:
        facility_id: Facility identifier.
        as_of_date: Snapshot date (default "2015-12-31").
    Returns:
        Gross square footage as a float.
    """

    return get_gross_square_footage(facility_id, as_of_date)


@_make_tool
def get_employee_count_tool(
    facility_id: int, *, as_of_date: str = "2015-12-31"
) -> int:
    """Return the employee head-count at a facility (generally irrelevant).

    Args:
        facility_id: Facility identifier.
        as_of_date: Snapshot date (default "2015-12-31").
    Returns:
        Employee count as an integer.
    """

    return get_employee_count(facility_id, as_of_date)

###############################################################################
# Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_all_locations_tool,
    find_locations_by_city_tool,
    get_location_details_tool,
    list_facilities_for_location_tool,
    list_measurement_types_tool,
    get_net_square_footage_tool,
    get_gross_square_footage_tool,
    get_employee_count_tool,
]
