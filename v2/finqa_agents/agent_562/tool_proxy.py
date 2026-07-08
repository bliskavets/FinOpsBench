from __future__ import annotations

"""tool_proxy.py
------------------
Expose the same set of utilities defined in *tools_augmented.py* to the
smolagents runtime expected by *agent_runner.py*.

Every underlying function is wrapped with the @_make_tool decorator so that
smolagents can build the appropriate JSON schema for tool invocation at
runtime.  A single public list – TOOLS – collects all wrapped callables in the
order the agent might wish to use them.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw (un-decorated) helpers from the augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_identifier,
    get_annual_operating_profit_by_id,
    calculate_growth_rate,
    format_percentage,
    list_all_segment_names,
    sum_quarterly_operating_profit,
    get_annual_net_sales,
)

# ---------------------------------------------------------------------------
# Primary tools – required for the optimal reasoning chain
# ---------------------------------------------------------------------------


@_make_tool
def get_segment_identifier_tool(segment_name: str) -> int:  # noqa: D401
    """Look up the internal numeric ID for a business segment.

    Args:
        segment_name: Exact business-segment name (e.g., "Aeronautics").
    Returns:
        Integer primary-key value from the *segments* table.
    """
    return get_segment_identifier(segment_name)


@_make_tool
def get_annual_operating_profit_by_id_tool(segment_id: int, year: int) -> float:
    """Fetch annual operating-profit (in millions USD).

    Args:
        segment_id: Numeric ID returned by *get_segment_identifier_tool*.
        year: Fiscal year of interest (e.g., 2014).
    Returns:
        Operating-profit amount in millions of USD.
    """
    return get_annual_operating_profit_by_id(segment_id, year)


@_make_tool
def calculate_growth_rate_tool(current: float, previous: float) -> float:
    """Compute percentage growth between two values.

    Args:
        current: Value for the current period.
        previous: Value for the comparison (prior) period.
    Returns:
        Percentage growth expressed as a float (e.g., 2.3).
    """
    return calculate_growth_rate(current, previous)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric percentage as a human-readable string.

    Args:
        value: Numeric percentage (e.g., 2.3456).
        decimals: Number of decimal places to include in the output string.
    Returns:
        Formatted percentage string such as "2.3%".
    """
    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal solution but
# provided to mirror the complete toolbox available to the agent.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_segment_names_tool() -> List[str]:
    """Return every business-segment name present in the database.

    Args:
    Returns:
        Alphabetically sorted list of segment names.
    """
    return list_all_segment_names()


@_make_tool
def sum_quarterly_operating_profit_tool(segment_id: int, year: int) -> float:
    """Aggregate quarterly rows into an annual operating-profit total.

    Args:
        segment_id: Numeric segment ID.
        year: Fiscal year.
    Returns:
        Annual operating-profit total obtained by summing quarterly data.
    """
    return sum_quarterly_operating_profit(segment_id, year)


@_make_tool
def get_annual_net_sales_tool(segment_id: int, year: int) -> float:
    """Fetch annual net-sales data (decoy metric).

    Args:
        segment_id: Numeric segment ID.
        year: Fiscal year.
    Returns:
        Net-sales amount in millions of USD.
    """
    return get_annual_net_sales(segment_id, year)


# ---------------------------------------------------------------------------
# Public export consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_segment_identifier_tool,
    get_annual_operating_profit_by_id_tool,
    calculate_growth_rate_tool,
    format_percentage_tool,
    # supplementary / decoys
    list_all_segment_names_tool,
    sum_quarterly_operating_profit_tool,
    get_annual_net_sales_tool,
]
