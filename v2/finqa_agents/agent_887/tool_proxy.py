from __future__ import annotations

"""
tool_proxy.py
-------------
This proxy module exposes *exact* thin wrappers around the helper
functions defined in ``tools_augmented.py`` but decorates them with the
``@tool`` decorator from *smolagents* so that the generic
``agent_runner.py`` can auto-discover them.

The only responsibility of the wrappers is to provide **Google-style
(docstring) metadata** that *smolagents* needs in order to build a
machine-readable JSON schema for each tool.  No additional business
logic is added – all heavy-lifting is delegated to the original helper
functions.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import *real* business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fleet_categories,
    list_event_categories,
    get_fleet_category_id,
    get_event_category_id,
    get_event_ids,
    get_event_detail_breakdown,
    get_event_total_count,
    get_total_count_for,
    # –– distractions
    get_average_fleet_age,
    list_aircraft_types_for_event,
)

###############################################################################
# Primary tools (required for solving the task)
###############################################################################


@_make_tool
def list_fleet_categories_tool() -> List[str]:
    """Return all available fleet category names.

    Returns:
        List[str]: A list such as ``["mainline", "regional"]`` sorted
        alphabetically.
    """

    return list_fleet_categories()


@_make_tool
def list_event_categories_tool() -> List[str]:
    """Return all recognised event category names.

    Returns:
        List[str]: Sorted list of event types, e.g.
        ``["delivery", "retirement", "storage"]``.
    """

    return list_event_categories()


@_make_tool
def get_fleet_category_id_tool(fleet_name: str) -> int:
    """Translate a fleet name to its internal numeric identifier.

    Args:
        fleet_name (str): Human-readable fleet label such as ``"mainline"``.

    Returns:
        int: Surrogate key used inside the database table ``fleet_categories``.
    """

    return get_fleet_category_id(fleet_name)


@_make_tool
def get_event_category_id_tool(event_name: str) -> int:
    """Translate an event category name to its internal numeric identifier.

    Args:
        event_name (str): Event label, e.g. ``"delivery"``.

    Returns:
        int: Surrogate key used inside ``event_categories``.
    """

    return get_event_category_id(event_name)


@_make_tool
def get_event_ids_tool(year: int, fleet_name: str, event_name: str) -> List[int]:
    """Retrieve IDs of yearly events that match the supplied filters.

    Args:
        year (int): Calendar year of interest (e.g. ``2016``).
        fleet_name (str): Fleet category name, e.g. ``"mainline"``.
        event_name (str): Event type, e.g. ``"retirement"``.

    Returns:
        List[int]: Primary-key values from the ``yearly_events`` table that
        satisfy the criteria.
    """

    return get_event_ids(year, fleet_name, event_name)


@_make_tool
def get_event_detail_breakdown_tool(event_id: int) -> List[Tuple[str, int]]:
    """Return the aircraft-type breakdown for a given yearly event.

    Args:
        event_id (int): Primary-key of a row in ``yearly_events``.

    Returns:
        List[Tuple[str, int]]: Tuples of ``(aircraft_type, count)`` describing
        the event's detail rows.
    """

    return get_event_detail_breakdown(event_id)


@_make_tool
def get_event_total_count_tool(event_id: int) -> int:
    """Aggregate the *count* column for one event.

    Args:
        event_id (int): Primary-key of a row in ``yearly_events``.

    Returns:
        int: Sum of ``count`` across all related detail rows (0 if none).
    """

    return get_event_total_count(event_id)


@_make_tool
def get_total_count_for_tool(year: int, fleet_name: str, event_name: str) -> int:
    """Convenience wrapper that computes the total aircraft count in one hop.

    Args:
        year (int): Calendar year of interest.
        fleet_name (str): Fleet category (e.g. ``"mainline"``).
        event_name (str): Event category (e.g. ``"delivery"``).

    Returns:
        int: Aggregated aircraft count for the specified combination.
    """

    return get_total_count_for(year, fleet_name, event_name)

###############################################################################
# Supplementary / distraction tools – not required for the optimal answer
###############################################################################


@_make_tool
def get_average_fleet_age_tool(fleet_name: str) -> float:
    """Return a fabricated average age for the supplied fleet (irrelevant).

    Args:
        fleet_name (str): Fleet category name.

    Returns:
        float: Average age in years (stub value).
    """

    return get_average_fleet_age(fleet_name)


@_make_tool
def list_aircraft_types_for_event_tool(event_id: int) -> List[str]:
    """List the distinct aircraft types involved in a yearly event.

    Args:
        event_id (int): Primary-key in ``yearly_events``.

    Returns:
        List[str]: Alphabetically sorted aircraft type names (counts excluded).
    """

    return list_aircraft_types_for_event(event_id)

# ---------------------------------------------------------------------------
# Public export expected by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_fleet_categories_tool,
    list_event_categories_tool,
    get_fleet_category_id_tool,
    get_event_category_id_tool,
    get_event_ids_tool,
    get_event_detail_breakdown_tool,
    get_event_total_count_tool,
    get_total_count_for_tool,
    # distractions
    get_average_fleet_age_tool,
    list_aircraft_types_for_event_tool,
]
