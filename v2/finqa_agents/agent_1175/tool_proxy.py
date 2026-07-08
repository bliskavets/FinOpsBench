from __future__ import annotations

"""tool_proxy.py
This file exposes the callable tools that the *smolagents* powered agent
will have access to.  Each wrapper below simply forwards the call to the
corresponding function implemented in *tools_augmented.py* but is decorated
with `@_make_tool` so that *smolagents* can auto-generate the JSON schema
required for function-calling models such as OpenAI’s.

The `TOOLS` list at the bottom is what `agent_runner.py` imports and feeds
into `ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* business-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_units,
    get_unit_operating_profit,
    list_years_with_operating_profit,
    sum_numbers,
    average_numbers,
    get_unit_net_sales,          # distractor – not needed for the optimal answer
    get_unit_operating_margin,   # distractor – ditto
)

# ---------------------------------------------------------------------------
# Wrappers registered as smolagents tools
# ---------------------------------------------------------------------------


@_make_tool
def list_business_units_tool(segment_name: str) -> List[str]:
    """Return the business units that compose *segment_name*.

    Args:
        segment_name: Business-segment name (e.g. "Electronic Systems").
    Returns:
        Alphabetically-sorted list of business-unit names.
    """

    return list_business_units(segment_name)


@_make_tool
def get_unit_operating_profit_tool(unit_name: str, year: int) -> float:
    """Operating profit (in millions USD) for *unit_name* in *year*.

    Args:
        unit_name: Business-unit name (e.g. "Mission Systems & Sensors").
        year: Fiscal year (e.g. 2009).
    Returns:
        Operating-profit value expressed in millions.
    """

    return get_unit_operating_profit(unit_name, year)


@_make_tool
def list_years_with_operating_profit_tool(segment_name: str) -> List[int]:
    """List fiscal years for which any operating-profit data exists for the segment.

    Args:
        segment_name: Name of the segment.
    Returns:
        Sorted list of years available in the database.
    """

    return list_years_with_operating_profit(segment_name)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of numbers.
    Returns:
        Sum of the supplied numbers.
    """

    return sum_numbers(values)


@_make_tool
def average_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values: List of numbers.
    Returns:
        Arithmetic mean of the supplied numbers.
    """

    return average_numbers(values)


# --------------------------- Distractor tools ---------------------------
# These are not required for the optimal solution but are exposed to match
# the tool set described in the system prompt.
# ------------------------------------------------------------------------


@_make_tool
def get_unit_net_sales_tool(unit_name: str, year: int) -> float:
    """Return *unit_name*'s net sales for *year* (in millions USD).

    Args:
        unit_name: Business-unit name.
        year: Fiscal year.
    Returns:
        Net-sales amount (millions USD).
    """

    return get_unit_net_sales(unit_name, year)


@_make_tool
def get_unit_operating_margin_tool(unit_name: str, year: int) -> float:
    """Return *unit_name*'s operating margin (%) for *year*.

    Args:
        unit_name: Business-unit name.
        year: Fiscal year.
    Returns:
        Operating-margin percentage value.
    """

    return get_unit_operating_margin(unit_name, year)


# ---------------------------------------------------------------------------
# The list imported by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_business_units_tool,
    get_unit_operating_profit_tool,
    list_years_with_operating_profit_tool,
    sum_numbers_tool,
    average_numbers_tool,
    get_unit_net_sales_tool,          # distractor
    get_unit_operating_margin_tool,   # distractor
]
