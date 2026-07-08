from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------
This file exposes the *finance-domain* helper functions implemented in
`tools_augmented.py` to the HuggingFace *smolagents* framework.
Each helper is wrapped with the `@tool` decorator shipped with
`smolagents.tools`.  The decorated callables are collected into the
public list `TOOLS`, which `agent_runner.py` expects to import.
"""

from typing import List, Tuple, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_segment_id,
    get_segment_children,
    get_financial_amount,
    get_amount_for_segment,
    list_all_segments,
    get_random_year_revenue,
    calculate_percentage,
)

###############################################################################
# Wrapper functions – every wrapper MUST have a return-type annotation so that
# *smolagents* can auto-generate the JSON schema for OpenAI function-calling.
###############################################################################


@_make_tool
def lookup_segment_id_tool(name: str) -> int:
    """Return the numeric **segment_id** that corresponds to *name*.

    Args:
        name: Human-readable segment name (e.g., "Merchant Services").
    Returns:
        Integer segment identifier.
    """
    return lookup_segment_id(name)


@_make_tool
def get_segment_children_tool(parent_name: str) -> List[str]:
    """List the direct child segments that roll up to *parent_name*.

    Args:
        parent_name: Name of the parent segment.
    Returns:
        Alphabetically-sorted list of child segment names.
    """
    return get_segment_children(parent_name)


@_make_tool
def get_financial_amount_tool(year: int, segment_id: int) -> int:
    """Retrieve the revenue (in thousands USD) for *(year, segment_id)*.

    Args:
        year: Fiscal year (e.g., 2006).
        segment_id: Numeric segment identifier.
    Returns:
        Revenue amount expressed in thousands of USD.
    """
    return get_financial_amount(year, segment_id)


@_make_tool
def get_amount_for_segment_tool(year: int, segment_name: str) -> int:
    """Convenience wrapper: revenue for *(year, segment_name)*.

    Args:
        year: Fiscal year.
        segment_name: Human-readable segment name.
    Returns:
        Revenue in thousands of USD.
    """
    return get_amount_for_segment(year, segment_name)


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return every segment name defined in the catalogue (noise generator)."""
    return list_all_segments()


@_make_tool
def get_random_year_revenue_tool(segment_name: str) -> Tuple[int, int]:
    """Return a random ``(year, revenue_thousands)`` pair for *segment_name*.

    Args:
        segment_name: Segment label.
    Returns:
        Tuple of year and revenue (thousands USD).
    """
    return get_random_year_revenue(segment_name)


@_make_tool
def calculate_percentage_tool(
    numerator: Union[int, float],
    denominator: Union[int, float],
    round_to_whole: bool = True,
) -> str:
    """Convert two numbers into a percentage string (e.g., "87%").

    Args:
        numerator: Part value.
        denominator: Whole value.
        round_to_whole: If True, round to the nearest whole percent.
    Returns:
        Percentage formatted as a string such as "87%".
    """
    return calculate_percentage(numerator, denominator, round_to_whole=round_to_whole)


###############################################################################
# Public list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    lookup_segment_id_tool,
    get_segment_children_tool,
    get_financial_amount_tool,
    get_amount_for_segment_tool,
    list_all_segments_tool,
    get_random_year_revenue_tool,
    calculate_percentage_tool,
]