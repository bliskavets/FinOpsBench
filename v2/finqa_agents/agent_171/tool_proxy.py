from __future__ import annotations

"""tool_proxy.py
=================
Expose the domain-specific helper functions defined in *tools_augmented.py*
through the @_make_tool decorator so that they can be invoked by the
*smolagents* runtime used in **agent_runner.py**.

The set of tools exported here mirrors exactly the list presented in the
`agent_system_prompt.txt` file and therefore must include:

1. get_geography_id
2. get_region_group_for_geo
3. list_geographies_for_segment_date
4. get_segment_id
5. list_segments
6. get_doors_snapshot
7. get_total_doors_for_segment_date
8. get_doors_for_geo_segment_by_name

Each wrapper function simply forwards the call to the corresponding function
from *tools_augmented.py* but carries a rich docstring so that
*smolagents* can automatically extract the parameter schema.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_geography_id,
    get_region_group_for_geo,
    list_geographies_for_segment_date,
    get_segment_id,
    list_segments,
    get_doors_snapshot,
    get_total_doors_for_segment_date,
    get_doors_for_geo_segment_by_name,
)

###############################################################################
# Wrapper functions – one per low-level helper in tools_augmented.py           #
###############################################################################


@_make_tool
def get_geography_id_tool(geo_name: str) -> int:  # noqa: D401
    """Return the surrogate ``geo_id`` for a geography name.

    Args:
        geo_name: The human-readable geography name (e.g. "Europe").

    Returns:
        The integer surrogate identifier stored in the database for
        *geo_name*.
    """

    return get_geography_id(geo_name)


@_make_tool
def get_region_group_for_geo_tool(geo_name: str) -> str:  # noqa: D401
    """Return the *region group* label for the supplied geography.

    This helper is mostly informative and is **not** required for the optimal
    reasoning path, but it is exposed to let the agent inspect meta-data.

    Args:
        geo_name: Geography name (case-insensitive).

    Returns:
        The textual region group (e.g. "EMEA", "North America").
    """

    return get_region_group_for_geo(geo_name)


@_make_tool
def list_geographies_for_segment_date_tool(segment_name: str, as_of: str) -> List[str]:  # noqa: D401,E501
    """List geographies that have data for a given segment at a given date.

    Args:
        segment_name: Business segment name – e.g. "Wholesale".
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``), e.g.
            "2010-04-03".

    Returns:
        A list of geography names (excluding the synthetic "Total") that have
        at least one ``door_snapshot`` row for *(segment_name, as_of)*.
    """

    return list_geographies_for_segment_date(segment_name, as_of)


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the surrogate ``segment_id`` for a business segment.

    Args:
        segment_name: The business segment name (e.g. "Wholesale").

    Returns:
        Integer surrogate identifier for *segment_name*.
    """

    return get_segment_id(segment_name)


@_make_tool
def list_segments_tool() -> List[str]:  # noqa: D401
    """Return all business-segment names present in the database.

    Args:
        None

    Returns:
        A list of segment names – e.g. ["Wholesale", "Retail", ...].
    """

    return list_segments()


@_make_tool
def get_doors_snapshot_tool(geo_id: int, segment_id: int, as_of: str) -> int:  # noqa: D401,E501
    """Return the number of doors for a (geo_id, segment_id, date) tuple.

    Args:
        geo_id: Surrogate identifier for the geography.
        segment_id: Surrogate identifier for the business segment.
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``).

    Returns:
        Integer door count corresponding to the supplied keys.
    """

    return get_doors_snapshot(geo_id, segment_id, as_of)


@_make_tool
def get_total_doors_for_segment_date_tool(segment_id: int, as_of: str) -> int:  # noqa: D401,E501
    """Return the worldwide *Total* door count for a segment/date.

    Args:
        segment_id: Surrogate identifier for the business segment.
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``).

    Returns:
        Integer door count recorded under the synthetic geography "Total" for
        the given segment/date.
    """

    return get_total_doors_for_segment_date(segment_id, as_of)


@_make_tool
def get_doors_for_geo_segment_by_name_tool(geo_name: str, segment_name: str, as_of: str) -> int:  # noqa: D401,E501
    """Convenience wrapper that resolves names internally before lookup.

    Args:
        geo_name: Geography name (e.g. "Europe").
        segment_name: Business segment name (e.g. "Wholesale").
        as_of: Snapshot date in ISO-8601 format (``YYYY-MM-DD``).

    Returns:
        Integer door count for the requested geography/segment/date.
    """

    return get_doors_for_geo_segment_by_name(geo_name, segment_name, as_of)

###############################################################################
# Public export consumed by agent_runner.py                                   #
###############################################################################

TOOLS = [
    get_geography_id_tool,
    get_region_group_for_geo_tool,
    list_geographies_for_segment_date_tool,
    get_segment_id_tool,
    list_segments_tool,
    get_doors_snapshot_tool,
    get_total_doors_for_segment_date_tool,
    get_doors_for_geo_segment_by_name_tool,
]
