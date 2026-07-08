from __future__ import annotations

"""tool_proxy.py
=================
Expose the business-domain helpers from ``tools_augmented.py`` as proper
*smolagents* tools so that they can be consumed by ``agent_runner.py``.

Every wrapper simply forwards the call to the underlying helper but – very
importantly – provides a **fully-specified docstring**.  The *smolagents*
JSON-schema generator requires that *all* parameters as well as the return
value are documented under *Args* / *Returns* sections, otherwise it raises a
``DocstringParsingException`` (this is what broke the previous version).
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_segments_by_keyword,
    get_parent_segment,
    list_child_segments,
    get_segment_revenue,
    calculate_percentage_change,
    top_segments_by_revenue,
    list_all_financial_statement_line_items,
)

################################################################################
# Core tools – required to solve the task
################################################################################


@_make_tool
def find_segments_by_keyword_tool(keyword: str) -> List[Tuple[int, str]]:  # noqa: D401,E501
    """Return segments whose names contain *keyword*.

    Args:
        keyword: Case-insensitive substring to look for within
            ``segment_name``.

    Returns:
        A list of ``(segment_id, segment_name)`` tuples sorted alphabetically.
    """
    return find_segments_by_keyword(keyword)


@_make_tool
def get_parent_segment_tool(segment_id: int) -> Optional[Tuple[int, str]]:  # noqa: D401,E501
    """Return the *parent* segment of **segment_id**.

    Args:
        segment_id: Identifier of the *child* segment whose parent should be
            retrieved.

    Returns:
        ``(parent_segment_id, parent_segment_name)`` when a parent exists, or
        ``None`` if *segment_id* already refers to a top-level segment.
    """
    return get_parent_segment(segment_id)


@_make_tool
def list_child_segments_tool(parent_segment_id: int) -> List[Tuple[int, str]]:  # noqa: D401,E501
    """List the *direct* children of a given parent segment.

    Args:
        parent_segment_id: Identifier of the parent segment.

    Returns:
        A list of ``(segment_id, segment_name)`` tuples – one per direct child.
    """
    return list_child_segments(parent_segment_id)


@_make_tool
def get_segment_revenue_tool(segment_id: int, year: int) -> float:  # noqa: D401,E501
    """Fetch revenue for a segment in a particular fiscal year.

    Args:
        segment_id: Identifier of the business segment.
        year: Fiscal year (e.g. ``2009``).

    Returns:
        Revenue expressed in **millions of USD**.
    """
    return get_segment_revenue(segment_id, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:  # noqa: D401,E501
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        new_value: More recent data point (numerator).
        old_value: Earlier data point (denominator).

    Returns:
        Percentage change (positive or negative) expressed *not* as a fraction
        but as a regular percentage number (e.g. ``25.0`` for +25 %).
    """
    return calculate_percentage_change(new_value, old_value)

################################################################################
# Supplementary / distraction tools – **not required** for the optimal plan
################################################################################


@_make_tool
def top_segments_by_revenue_tool(year: int, n: int = 3) -> List[Tuple[str, float]]:  # noqa: D401,E501
    """Return the *n* segments with the highest revenue for *year*.

    Args:
        year: Fiscal year of interest.
        n: How many top segments to return (default: 3).

    Returns:
        A list of ``(segment_name, revenue_millions)`` tuples ordered by
        descending revenue.  Provided mainly as a decoy.
    """
    return top_segments_by_revenue(year, n)


@_make_tool
def list_all_financial_statement_line_items_tool(year: int) -> List[Tuple[str, float]]:  # noqa: D401,E501
    """Return decorative income-statement line items for *year*.

    Args:
        year: Fiscal year whose line items are requested.

    Returns:
        A list of ``(line_item, amount)`` tuples originating from the
        *financial_statements* table.  This tool is *not* needed to solve the
        main question; it merely broadens the tool surface for the agent.
    """
    return list_all_financial_statement_line_items(year)

################################################################################
# Public aggregate – this is what `agent_runner.py` imports
################################################################################

TOOLS = [
    find_segments_by_keyword_tool,
    get_parent_segment_tool,
    list_child_segments_tool,
    get_segment_revenue_tool,
    calculate_percentage_change_tool,
    top_segments_by_revenue_tool,
    list_all_financial_statement_line_items_tool,
]
