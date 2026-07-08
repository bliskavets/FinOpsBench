from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions found in *tools_augmented.py* as
`smolagents`-compatible tools so that *agent_runner.py* can import and use
them.

The wrappings here mirror those in *agent.py* but are kept separate to avoid
forcing the user to import the full reference agent when they want to plug in
their own reasoning logic.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    list_revenue_categories,
    list_regions,
    get_net_revenue,
    sum_numbers,
    compute_percentage,
)

###############################################################################
# 1️⃣  Wrap the raw helper functions with the @_make_tool decorator
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment identifiers present in the finance DB."""

    return list_segments()


@_make_tool
def list_revenue_categories_tool(segment: str) -> List[str]:
    """List the canonical revenue categories for a given business segment.

    Args:
        segment: Business-segment identifier (case-insensitive).

    Returns:
        A list with canonical revenue-category names that belong to *segment*.
    """

    return list_revenue_categories(segment)


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the geographical regions used when splitting revenues."""

    return list_regions()


@_make_tool
def get_net_revenue_tool(category: str, year: int, region: str) -> float:
    """Fetch the net-revenue amount for a specific *category*, *year* and *region*.

    Args:
        category: Canonical revenue-category identifier.
        year: Fiscal year (e.g., 2011).
        region: Geographical region identifier (e.g., "Americas").

    Returns:
        Net revenue expressed in millions of USD. Returns ``0.0`` if the
        combination is missing from the dataset.
    """

    return get_net_revenue(category, year, region)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of numeric values.

    Returns:
        The sum of *values*.
    """

    return sum_numbers(values)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.

    Returns:
        Percentage string rounded to the nearest integer and suffixed with
        "%" (e.g., "52%"). If *whole* is zero, returns the string
        "undefined".
    """

    return compute_percentage(part, whole)

###############################################################################
# 2️⃣  List of tools expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_segments_tool,
    list_revenue_categories_tool,
    list_regions_tool,
    get_net_revenue_tool,
    sum_numbers_tool,
    compute_percentage_tool,
]

# The variable `TOOLS` is what *agent_runner.py* imports and passes to the
# smolagents `ToolCallingAgent`.  No additional symbols are required.
