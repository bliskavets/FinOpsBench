from __future__ import annotations

"""tool_proxy.py

A thin *adapter* layer that wraps the helpers from ``tools_augmented.py`` with
`@_make_tool` so they can be consumed by HuggingFace's *smolagents* library.

It exposes a public list ``TOOLS`` that the upstream ``agent_runner.py``
imports.  Each wrapped function **must** have a fully-specified Google style
(or NumPy style) docstring including *every* argument so that *smolagents* can
successfully build a JSON schema for function-calling.  Omitting a parameter
explanation causes a ``DocstringParsingException`` – the root cause of the
previous crash.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_segments,
    list_all_regions,
    get_total_sales_for_segment,
    get_segment_region_sales,
    get_operating_profit,
    get_total_sales_for_region,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return the names of all business segments in the synthetic database.

    Returns:
        List[str]: Sorted list of segment names (e.g. ["Consumer Packaging", ...]).
    """

    return list_all_segments()


@_make_tool
def list_all_regions_tool() -> List[str]:
    """Return the human-readable names of every geographic region.

    Returns:
        List[str]: Sorted list of region names (e.g. ["North America", "Europe"…]).
    """

    return list_all_regions()


@_make_tool
def get_total_sales_for_segment_tool(segment_name: str, year: int) -> float:
    """Get *total* net sales for a business segment in a fiscal year.

    Args:
        segment_name (str): Segment name, e.g. ``"Consumer Packaging"``.
        year (int): Four-digit fiscal year, e.g. ``2015``.

    Returns:
        float: Net sales expressed in **millions of USD** for the specified
        segment and year.
    """

    return get_total_sales_for_segment(segment_name, year)


@_make_tool
def get_segment_region_sales_tool(segment_name: str, region_name: str, year: int) -> float:
    """Get sales for *segment* **within** a *region* and *year*.

    Args:
        segment_name (str): Segment name, e.g. ``"Consumer Packaging"``.
        region_name (str): Region name, e.g. ``"North America"``.
        year (int): Four-digit fiscal year.

    Returns:
        float: Net sales (millions USD) for the given *(segment, region, year)*
        combination.
    """

    return get_segment_region_sales(segment_name, region_name, year)


@_make_tool
def get_operating_profit_tool(segment_name: str, year: int) -> float:
    """Return operating profit for a segment & year.

    Args:
        segment_name (str): Name of the business segment, e.g. ``"Consumer Packaging"``.
        year (int): Four-digit fiscal year, e.g. ``2015``.

    Returns:
        float: Operating profit expressed in **millions of USD** for the given
        segment and year.
    """

    return get_operating_profit(segment_name, year)


@_make_tool
def get_total_sales_for_region_tool(region_name: str, year: int) -> float:
    """Return aggregate sales across *all* segments for a region & year.

    Args:
        region_name (str): Region of interest, e.g. ``"Europe"``.
        year (int): Four-digit fiscal year.

    Returns:
        float: Total net sales (millions USD) in the specified region and year.
    """

    return get_total_sales_for_region(region_name, year)


###############################################################################
# Public list of tools – imported by agent_runner.py
###############################################################################

TOOLS = [
    list_all_segments_tool,
    list_all_regions_tool,
    get_total_sales_for_segment_tool,
    get_segment_region_sales_tool,
    get_operating_profit_tool,
    get_total_sales_for_region_tool,
]
