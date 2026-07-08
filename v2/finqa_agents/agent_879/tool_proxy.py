from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the domain-specific helper functions contained in
`tools_augmented.py` as *smolagents* compatible tools so that
`agent_runner.py` can import and use them.

The public contract expected by agent_runner.py is a module-level variable
`TOOLS` that is a **list** of decorated callables.  Each callable is produced
with the `@smolagents.tools.tool` decorator, which turns an ordinary Python
function into a *Tool* object understood by the `smolagents` framework.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool  # decorator alias

# ---------------------------------------------------------------------------
# Import the low-level helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_region_id,
    list_child_regions,
    get_door_count,
    get_total_door_count,
    get_channel_sales,
    list_major_regions,
)

###############################################################################
# Wrap each helper with @_make_tool so the agent can invoke them via JSON I/O
###############################################################################

@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Return the internal numeric identifier for a geographic *region*.

    Args:
        region_name: Human-readable region label such as "Asia", "Europe",
            or "World" (case-insensitive).

    Returns:
        An integer that uniquely identifies the region in the database.
    """
    return get_region_id(region_name)


@_make_tool
def list_child_regions_tool(parent_region_id: int) -> List[Tuple[int, str]]:
    """List direct children of the supplied `parent_region_id`.

    Args:
        parent_region_id: Numeric ID obtained from `get_region_id_tool`.

    Returns:
        A list of tuples `(region_id, region_name)` sorted alphabetically by
        `region_name`.  An empty list indicates that the parent is a *leaf*.
    """
    return list_child_regions(parent_region_id)


@_make_tool
def get_door_count_tool(region_id: int, as_of_date: str) -> int:
    """Return wholesale door count for `region_id` on `as_of_date`.

    Args:
        region_id: Integer region identifier.
        as_of_date: Snapshot date in the form "YYYY-MM-DD" (e.g. "2014-03-29").

    Returns:
        Number of wholesale segment "doors" for the region/date combination.
    """
    return get_door_count(region_id, as_of_date)


@_make_tool
def get_total_door_count_tool(as_of_date: str) -> int:
    """Return the *world-wide* wholesale door count for `as_of_date`.

    Args:
        as_of_date: Snapshot date in the form "YYYY-MM-DD".

    Returns:
        Total number of doors across all regions for the specified date.
    """
    return get_total_door_count(as_of_date)


###############################################################################
# Supplementary / distraction tools – not needed for optimal reasoning path
###############################################################################

@_make_tool
def get_channel_sales_tool(region_name: str, fiscal_year: str, channel: str) -> float:
    """Return sales dollars for a region / fiscal year / channel (decoy tool).

    Args:
        region_name: Region name (e.g., "Asia").
        fiscal_year: Fiscal year label (e.g., "2014").
        channel: Channel name – one of "wholesale", "retail", "e-commerce".

    Returns:
        Total USD sales amount for the specified combination.
    """
    return get_channel_sales(region_name, fiscal_year, channel)


@_make_tool
def list_major_regions_tool(as_of_date: str) -> List[str]:
    """Return top-level regions (children of "World") that have data for the date.

    Args:
        as_of_date: Snapshot date in the form "YYYY-MM-DD".

    Returns:
        List of region names present in the snapshot on that date.
    """
    return list_major_regions(as_of_date)


# ---------------------------------------------------------------------------
# Public export – the list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_region_id_tool,
    list_child_regions_tool,
    get_door_count_tool,
    get_total_door_count_tool,
    get_channel_sales_tool,   # distractor
    list_major_regions_tool,  # exploration helper
]
