from __future__ import annotations

"""tool_proxy.py
=================
Expose the domain-specific helper functions implemented in ``tools_augmented``
as *smolagents*-compatible tools.  Each wrapper **must** contain a properly
structured docstring with an ``Args`` / ``Returns`` section so that
*smolagents* can auto-generate the JSON schema required for function calls.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_regions,
    fetch_region_id,
    fetch_reserve_type_id,
    fetch_reserve_volume,
    calculate_percentage,
    list_available_years,
    get_average_reserve_volume,
)

###############################################################################
# Core tool wrappers
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return every region name stored in the synthetic finance database.

    Args:
        None

    Returns:
        A list of region names (e.g. ``["US Onshore", "Canada", ...]``).
    """

    return list_regions()


@_make_tool
def fetch_region_id_tool(region_name: str) -> int:
    """Translate a region name to its internal primary-key identifier.

    Args:
        region_name: Human-readable region label (case-insensitive), e.g.
            ``"US Onshore"``.

    Returns:
        The integer *id* that uniquely identifies the region inside the
        ``regions`` table.
    """

    return fetch_region_id(region_name)


@_make_tool
def fetch_reserve_type_id_tool(reserve_type_name: str) -> int:
    """Translate a reserve-type label to its internal identifier.

    Args:
        reserve_type_name: Human-readable reserve-type label such as
            ``"Proved Undeveloped"``.

    Returns:
        The integer *id* of the reserve-type inside the ``reserve_types`` table.
    """

    return fetch_reserve_type_id(reserve_type_name)


@_make_tool
def fetch_reserve_volume_tool(
    region_id: int, reserve_type_id: int, year: int
) -> float:
    """Return the reserve volume (MMboe) for a region/type/year combination.

    Args:
        region_id: Integer identifier from ``regions``.
        reserve_type_id: Integer identifier from ``reserve_types``.
        year: Calendar year (e.g. ``2010``).

    Returns:
        Reserve volume in *millions of barrels of oil equivalent* (MMboe).
    """

    return fetch_reserve_volume(region_id, reserve_type_id, year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places to keep (default ``1``).

    Returns:
        A formatted string like ``"49.4%"``.
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Supplementary / distractor wrappers
###############################################################################


@_make_tool
def list_available_years_tool(region_name: Optional[str] = None) -> List[int]:
    """Return distinct calendar years present in the database.

    Args:
        region_name: (Optional) If supplied, restrict the search to the given
            region name; otherwise return the union across all regions.

    Returns:
        A sorted list of years (e.g. ``[2010, 2011]``).
    """

    return list_available_years(region_name)


@_make_tool
def get_average_reserve_volume_tool(
    region_name: str, reserve_type_name: str
) -> float:
    """Return the mean reserve volume across all years for a given region/type.

    Args:
        region_name: Human-readable region label, e.g. ``"Canada"``.
        reserve_type_name: Reserve-type label, e.g. ``"Proved Developed"``.

    Returns:
        The arithmetic mean reserve volume in MMboe.
    """

    return get_average_reserve_volume(region_name, reserve_type_name)

###############################################################################
# Public list expected by agent_runner.py
###############################################################################

TOOLS = [
    list_regions_tool,
    fetch_region_id_tool,
    fetch_reserve_type_id_tool,
    fetch_reserve_volume_tool,
    calculate_percentage_tool,
    list_available_years_tool,
    get_average_reserve_volume_tool,
]
