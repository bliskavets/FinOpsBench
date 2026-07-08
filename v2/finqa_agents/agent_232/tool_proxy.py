from __future__ import annotations

"""tool_proxy.py – wraps low-level helpers from tools_augmented.py so that they
can be consumed by *smolagents* via JSON-tool calls.

Every public helper in tools_augmented.py is re-exported here through a thin
wrapper created with the `@_make_tool` decorator.  The decorated wrappers are
collected in the `TOOLS` list which agent_runner.py expects to import.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_business_segments,
    list_all_metrics,
    get_available_years_for_segment_metric,
    get_metric_value,
    calculate_difference,
    lookup_currency_symbol,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_all_business_segments_tool() -> List[str]:
    """Return all business-segment names that have financial data recorded.

    Args:
    Returns:
        List[str]: Alphabetically sorted list of segment names.
    """

    return list_all_business_segments()


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return the set of financial metric identifiers stored in the warehouse.

    Args:
    Returns:
        List[str]: Metric names (e.g. ``net_revenue``, ``operating_income``).
    """

    return list_all_metrics()


@_make_tool
def get_available_years_for_segment_metric_tool(segment: str, metric: str) -> List[int]:
    """Return fiscal years that contain data for the given *segment/metric* pair.

    Args:
        segment (str): Exact business-segment name (case-sensitive).
        metric  (str): Metric identifier (e.g. ``net_revenue``).
    Returns:
        List[int]: Sorted list of available fiscal years.
    """

    return get_available_years_for_segment_metric(segment, metric)


@_make_tool
def get_metric_value_tool(segment: str, metric: str, year: int) -> Optional[int]:
    """Fetch the numeric value (in millions USD) for a specific data point.

    Args:
        segment (str): Business-segment name.
        metric  (str): Metric name.
        year    (int): Fiscal year (e.g. ``2016``).
    Returns:
        Optional[int]: Amount in millions of USD or ``None`` if the record is missing.
    """

    return get_metric_value(segment, metric, year)


@_make_tool
def calculate_difference_tool(later_value: int, earlier_value: int) -> int:
    """Compute the change between two numeric values.

    Args:
        later_value (int): The more recent value.
        earlier_value (int): The comparison (earlier) value.
    Returns:
        int: ``later_value – earlier_value`` (negative means a decline).
    """

    return calculate_difference(later_value, earlier_value)


@_make_tool
def lookup_currency_symbol_tool(currency_code: str) -> Optional[str]:
    """Return the symbol for a given ISO currency code.

    Args:
        currency_code (str): ISO currency code such as ``USD`` or ``EUR``.
    Returns:
        Optional[str]: Currency symbol (e.g. ``$``) or ``None`` if unknown.
    """

    return lookup_currency_symbol(currency_code)

###############################################################################
# List of tools exposed to agent_runner.py                                    #
###############################################################################

TOOLS = [
    list_all_business_segments_tool,
    list_all_metrics_tool,
    get_available_years_for_segment_metric_tool,
    get_metric_value_tool,
    calculate_difference_tool,
    lookup_currency_symbol_tool,
]