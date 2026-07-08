from __future__ import annotations

"""tool_proxy.py
A thin adapter that exposes the low-level helpers found in ``tools_augmented.py``
through *smolagents*-compatible tools.  The list of exported tools **must** be
named ``TOOLS`` so that ``agent_runner.py`` can import it directly.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# 1️⃣  Import the raw helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_states,
    get_location_ids_by_state,
    get_facility_type,
    get_bond_ids_by_location,
    list_metrics_for_bond,
    get_metric_amount_for_bond,
    get_bond_name,
)

# ---------------------------------------------------------------------------
# 2️⃣  Wrap every helper with the @_make_tool decorator so that *smolagents*
#     can discover their signatures and generate the appropriate JSON schema
#     for tool calling.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # noqa: N812 – keep alias short


@_make_tool
def list_all_states_tool() -> List[str]:
    """Return all U.S. states that have at least one facility.

    Returns:
        List[str]: Alphabetically sorted list of distinct state names.
    """

    return list_all_states()


@_make_tool
def get_location_ids_by_state_tool(state: str) -> List[int]:
    """Return IDs of all facilities located in the specified state.

    Args:
        state (str): U.S. state name (case-insensitive).

    Returns:
        List[int]: Sorted list of ``location`` table primary keys.
    """

    return get_location_ids_by_state(state)


@_make_tool
def get_facility_type_tool(location_id: int) -> Optional[str]:
    """Return the facility type for a given location ID.

    Args:
        location_id (int): Primary key from the ``locations`` table.

    Returns:
        Optional[str]: Facility type (e.g. "distribution center") or ``None``
        if the ID does not exist.
    """

    return get_facility_type(location_id)


@_make_tool
def get_bond_ids_by_location_tool(location_id: int) -> List[int]:
    """Return all bond IDs associated with a particular facility.

    Args:
        location_id (int): Identifier of the facility.

    Returns:
        List[int]: List of bond primary keys linked to the location.
    """

    return get_bond_ids_by_location(location_id)


@_make_tool
def list_metrics_for_bond_tool(bond_id: int) -> List[str]:
    """List all financial metric names stored for a bond.

    Args:
        bond_id (int): Primary key of the bond.

    Returns:
        List[str]: Metric names such as ["authorized", "drawn", "yield"].
    """

    return list_metrics_for_bond(bond_id)


@_make_tool
def get_metric_amount_for_bond_tool(bond_id: int, metric: str) -> Optional[float]:
    """Retrieve the value (in millions USD) of a specific metric for a bond.

    Args:
        bond_id (int): Bond identifier.
        metric (str): Metric name (case-insensitive), e.g. "authorized".

    Returns:
        Optional[float]: Amount in millions, or ``None`` if unavailable.
    """

    return get_metric_amount_for_bond(bond_id, metric)


@_make_tool
def get_bond_name_tool(bond_id: int) -> Optional[str]:
    """Return the descriptive name of a bond.

    Args:
        bond_id (int): Primary key of the bond.

    Returns:
        Optional[str]: The bond's full name or ``None`` if not found.
    """

    return get_bond_name(bond_id)


# ---------------------------------------------------------------------------
# 3️⃣  Public list imported by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_states_tool,
    get_location_ids_by_state_tool,
    get_facility_type_tool,
    get_bond_ids_by_location_tool,
    list_metrics_for_bond_tool,
    get_metric_amount_for_bond_tool,
    get_bond_name_tool,
]
