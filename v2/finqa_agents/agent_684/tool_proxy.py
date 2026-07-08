from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Wrap the helper functions defined in ``tools_augmented.py`` with the
``@tool`` decorator provided by *smolagents* so that they can be invoked by a
`ToolCallingAgent`.  The agent_runner.py script simply imports the list named
``TOOLS`` from this module – therefore **the signature and exhaustive list of
exported tools must exactly match what the agent code expects**.

The only runtime issue we previously encountered was that *smolagents* parses
function doc-strings to auto-generate JSON-schemas for tool calls; the earlier
version lacked explicit *Args / Returns* documentation for parameters, which
caused a ``DocstringParsingException``.  The docstrings below now satisfy
*smolagents*' requirements.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level DB helper imports (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_regions,
    get_region_id,
    get_monthly_industrial_packaging_sales,
    get_total_industrial_packaging_sales,
    list_years_with_total_sales,
    get_region_yearly_industrial_packaging_sales,
    get_other_segment_sales,
)

###############################################################################
#                          Wrapper helpers → tools                            #
###############################################################################

@_make_tool
def list_all_regions_tool() -> List[str]:
    """Return all Industrial-Packaging geographic regions recorded in the DB.

    Args:
    Returns:
        A list of region names (strings).  Example: ``["Asia Pacific", "North America", ...]``.
    """
    return list_all_regions()


@_make_tool
def get_region_id_tool(region_name: str) -> int:
    """Convert a human-readable *region name* into its internal numeric id.

    Args:
        region_name: Region name **case-insensitive** (e.g. ``"North America"``).

    Returns:
        The integer ``region_id`` used internally by the database (e.g. ``1``).
    """
    return get_region_id(region_name)


@_make_tool
def get_monthly_industrial_packaging_sales_tool(year: int, region_id: int) -> List[float]:
    """Retrieve the 12 monthly Industrial-Packaging sales values.

    Args:
        year:       Fiscal year (e.g. ``2013``).
        region_id:  Internal numeric identifier of the region (see ``get_region_id_tool``).

    Returns:
        A list of **12** floats – January through December – each representing
        sales expressed in *millions* of USD.
    """
    return get_monthly_industrial_packaging_sales(year, region_id)


@_make_tool
def get_total_industrial_packaging_sales_tool(year: int) -> float:
    """Return total Industrial-Packaging sales for a given year.

    Args:
        year: Fiscal year of interest (e.g. ``2013``).

    Returns:
        Total Industrial-Packaging net sales expressed in **billions** of USD.
    """
    return get_total_industrial_packaging_sales(year)


@_make_tool
def list_years_with_total_sales_tool() -> List[int]:
    """List all fiscal years for which total Industrial-Packaging sales exist.

    Args:
    Returns:
        A list of integer years in ascending order, e.g. ``[2011, 2012, 2013, 2014]``.
    """
    return list_years_with_total_sales()


@_make_tool
def get_region_yearly_industrial_packaging_sales_tool(year: int, region_id: int) -> float:
    """Return a region's yearly Industrial-Packaging sales.

    Args:
        year:      Fiscal year (e.g. ``2013``).
        region_id: Numeric identifier of the region (see ``get_region_id_tool``).

    Returns:
        Yearly Industrial-Packaging sales for the region, in **billions** of USD.
    """
    return get_region_yearly_industrial_packaging_sales(year, region_id)


@_make_tool  # Decoy – not required for optimal answer but exposed for completeness
def get_other_segment_sales_tool(year: int, segment: str) -> float:
    """Return sales for an *unrelated* business segment.

    Args:
        year:    Fiscal year (e.g. ``2013``).
        segment: Segment name (case-insensitive), e.g. ``"Consumer Packaging"``.

    Returns:
        Segment sales expressed in **billions** of USD.
    """
    return get_other_segment_sales(year, segment)

###############################################################################
#                          Export: list of tools                              #
###############################################################################

TOOLS = [
    list_all_regions_tool,
    get_region_id_tool,
    get_monthly_industrial_packaging_sales_tool,
    get_total_industrial_packaging_sales_tool,
    list_years_with_total_sales_tool,
    get_region_yearly_industrial_packaging_sales_tool,
    get_other_segment_sales_tool,
]
