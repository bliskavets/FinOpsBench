from __future__ import annotations

"""tool_proxy.py – Exposes every domain-specific helper in tools_augmented.py
as a *smolagents* compatible tool.  The agent_runner.py script simply imports
`TOOLS` from this module and passes it to the ToolCallingAgent factory.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    get_segments_under_business_group,
    get_reported_revenue,
    get_bulk_reported_revenue,
    get_adjustments,
    sum_amounts,
    subtract,
    get_currency_effects,
)

# ---------------------------------------------------------------------------
# One thin @_make_tool wrapper per public function so *smolagents* can discover
# them and auto-generate the JSON schema for each call signature.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return every revenue-generating segment contained in the database.

    Returns:
        List[str]: Ordered list with segment names, e.g.
            `["Treasury Services", "Investor Services", …]`.
    """

    return list_all_segments()


@_make_tool
def get_segments_under_business_group_tool(group_name: str) -> List[str]:
    """Return the segments that roll-up to a higher-level business group.

    Args:
        group_name (str): Business group name (case-insensitive). Example:
            "Total Treasury & Securities Services".

    Returns:
        List[str]: Constituent segment names.  Empty list if mapping unknown.
    """

    return get_segments_under_business_group(group_name)


@_make_tool
def get_reported_revenue_tool(year: int, segment_name: str) -> Optional[int]:
    """Fetch the officially reported revenue for a single segment and year.

    Args:
        year (int): Fiscal year (e.g. 2003).
        segment_name (str): Segment whose revenue is requested.

    Returns:
        Optional[int]: Amount in millions of USD, or **None** if unavailable.
    """

    return get_reported_revenue(year, segment_name)


@_make_tool
def get_bulk_reported_revenue_tool(
    year: int, segment_list: List[str]
) -> List[Tuple[str, int]]:
    """Fetch reported revenue for multiple segments at once.

    Args:
        year (int): Fiscal year.
        segment_list (List[str]): Collection of segment names.

    Returns:
        List[Tuple[str, int]]: Tuples of `(segment_name, reported_amount)`.
    """

    return get_bulk_reported_revenue(year, segment_list)


@_make_tool
def get_adjustments_tool(
    year: int, adjustment_type: Optional[str] = None
) -> List[Tuple[Optional[str], str, int]]:
    """Retrieve revenue adjustments (e.g., special gains) for a given year.

    Args:
        year (int): Fiscal year (e.g. 2003).
        adjustment_type (Optional[str]): When provided (e.g. "special_gain"),
            results will be filtered to that type.

    Returns:
        List[Tuple[Optional[str], str, int]]: Each tuple is
            `(segment_name_or_None, description, amount_millions)`.
    """

    return get_adjustments(year, adjustment_type)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of numbers in *amounts*.

    Args:
        amounts (List[int]): Values to be added.

    Returns:
        int: Sum of the supplied integers.
    """

    return sum_amounts(amounts)


@_make_tool
def subtract_tool(minuend: int, subtrahend: int) -> int:
    """Return `minuend – subtrahend`.

    Args:
        minuend (int): Number from which to subtract.
        subtrahend (int): Number to subtract.

    Returns:
        int: The difference.
    """

    return subtract(minuend, subtrahend)


@_make_tool
def get_currency_effects_tool(year: int) -> List[int]:
    """Return currency translation gains/losses for the specified year.

    Args:
        year (int): Fiscal year (e.g. 2003).

    Returns:
        List[int]: Currency effect amounts (positive or negative).
    """

    return get_currency_effects(year)


# ---------------------------------------------------------------------------
# Public list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_segments_tool,
    get_segments_under_business_group_tool,
    get_reported_revenue_tool,
    get_bulk_reported_revenue_tool,
    get_adjustments_tool,
    sum_amounts_tool,
    subtract_tool,
    get_currency_effects_tool,
]
