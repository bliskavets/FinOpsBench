from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
A thin wrapper around the helpers defined in `tools_augmented.py` so that they
can be consumed by *smolagents*.  Each wrapper is decorated with
`@smolagents.tools.tool` which automatically turns the regular Python function
into an object that the `ToolCallingAgent` knows how to call.

IMPORTANT – smolagents parses the docstring to build a JSON schema.  Therefore
EVERY argument **must** be documented under an ``Args:`` section (Google-style
is the safest).  Failure to do so raises a ``DocstringParsingException``.
"""

from typing import List, Dict, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic functions (no direct SQL allowed).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    list_line_items,
    get_revenue_amount,
    get_all_revenues_for_year,
    compute_percentage,
)

# ---------------------------------------------------------------------------
# Wrapped tool functions
# ---------------------------------------------------------------------------


@_make_tool
def list_all_segments_tool() -> List[str]:
    """Return every business-segment recorded in the warehouse.

    Returns:
        List[str]: Alphabetically sorted list of segment names, e.g.
            ``["Investing & Lending", "Investment Banking"]``.
    """

    return list_all_segments()


@_make_tool
def list_line_items_tool(segment_name: str) -> List[str]:
    """List all revenue line-items that belong to *segment_name*.

    Args:
        segment_name (str): Exact name of the business segment
            (case-insensitive), e.g. "Investing & Lending".

    Returns:
        List[str]: Alphabetically sorted list of line-item names for the
            specified segment.
    """

    return list_line_items(segment_name)


@_make_tool
def get_revenue_amount_tool(segment_name: str, line_item_name: str, year: int) -> float:
    """Fetch the recognised amount for *segment → line-item → year*.

    Args:
        segment_name (str): Name of the business segment,
            e.g. "Investing & Lending".
        line_item_name (str): Name of the revenue line-item,
            e.g. "Debt Securities and Loans".
        year (int): Fiscal year of interest, e.g. ``2013``.

    Returns:
        float: Amount recognised, expressed in **millions of USD**.
    """

    return get_revenue_amount(segment_name, line_item_name, year)


@_make_tool
def get_all_revenues_for_year_tool(year: int) -> Dict[Tuple[str, str], float]:
    """Return a mapping of ALL (segment, line-item) figures for *year*.

    Args:
        year (int): Fiscal year to query, e.g. ``2013``.

    Returns:
        Dict[Tuple[str, str], float]: Keys are ``(segment_name, line_item_name)``
            tuples; values are amounts in millions of USD.
    """

    return get_all_revenues_for_year(year)


@_make_tool
def compute_percentage_tool(part_value: float, total_value: float, decimal_places: int = 2) -> float:
    """Utility helper that calculates ``part_value / total_value × 100``.

    Args:
        part_value (float): Numerator of the percentage calculation.
        total_value (float): Denominator (must be non-zero).
        decimal_places (int, optional): Number of decimal places to round to.
            Defaults to ``2``.

    Returns:
        float: Percentage rounded to *decimal_places* decimal places.
    """

    return compute_percentage(part_value, total_value, decimal_places)


# ---------------------------------------------------------------------------
# List consumed by `agent_runner.py`.
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_segments_tool,
    list_line_items_tool,
    get_revenue_amount_tool,
    get_all_revenues_for_year_tool,
    compute_percentage_tool,
]
