from __future__ import annotations

"""tool_proxy.py
Expose the helpers present in *tools_augmented.py* as *smolagents* tools.
Each wrapper is decorated with ``@_make_tool`` so that the agent runner can
serialise its signature into JSON.  The docstring of **every** function
includes a description for *all* parameters and the return value – a strict
requirement of the ``smolagents`` schema generator.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic functions (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments as _list_segments,
    list_metrics as _list_metrics,
    get_segment_id as _get_segment_id,
    get_metric_id as _get_metric_id,
    get_metric_value as _get_metric_value,
    get_metric_value_by_name as _get_metric_value_by_name,
    get_metric_across_segments as _get_metric_across_segments,
    calculate_percentage as _calculate_percentage,
    ratio as _ratio,
)

###############################################################################
# Decorated thin wrappers – the only purpose is to provide rich docstrings so
# that *smolagents* can auto-generate the required JSON schema.
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business-segment names present in the database.

    Args:
        None
    Returns:
        A list of segment names in alphabetical order.
    """

    return _list_segments()


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return all metric names that can be queried.

    Args:
        None
    Returns:
        A list of metric identifiers such as ``"transaction_revenues"`` or
        ``"total_net_revenues"``.
    """

    return _list_metrics()


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Translate a *segment name* into its internal numeric identifier.

    Args:
        segment_name: Human-readable business-segment name, e.g.
            ``"Investment Management"``.
    Returns:
        The integer ``segment_id`` used by the database.
    """

    return _get_segment_id(segment_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a *metric name* into its internal numeric identifier.

    Args:
        metric_name: Name of the metric, e.g. ``"total_net_revenues"``.
    Returns:
        The integer ``metric_id`` used by the database.
    """

    return _get_metric_id(metric_name)


@_make_tool
def get_metric_value_tool(segment_id: int, year: int, metric_name: str) -> float:
    """Fetch a metric value (in millions of USD).

    Args:
        segment_id: Numeric identifier of the business segment.
        year: Fiscal year, for example ``2012``.
        metric_name: Metric to retrieve, e.g. ``"transaction_revenues"``.
    Returns:
        The metric value expressed in **millions** of USD.
    """

    return _get_metric_value(segment_id, year, metric_name)


@_make_tool
def get_metric_value_by_name_tool(segment_name: str, year: int, metric_name: str) -> float:
    """Convenience wrapper – fetch a metric by *segment name* directly.

    Args:
        segment_name: Human-readable business-segment name.
        year: Fiscal year, e.g. ``2012``.
        metric_name: Metric to retrieve, e.g. ``"total_net_revenues"``.
    Returns:
        The metric value expressed in **millions** of USD.
    """

    return _get_metric_value_by_name(segment_name, year, metric_name)


@_make_tool
def get_metric_across_segments_tool(year: int, metric_name: str) -> Dict[str, float]:
    """Return a mapping of *segment name ➔ value* for the requested metric.

    Args:
        year: Fiscal year, e.g. ``2012``.
        metric_name: Metric whose values will be retrieved across all segments.
    Returns:
        A dictionary mapping each segment name to the corresponding metric
        value (in millions of USD).
    """

    return _get_metric_across_segments(year, metric_name)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> str:
    """Calculate a percentage and format it with a trailing percent sign.

    Args:
        numerator: The part value.
        denominator: The whole value (cannot be zero).
    Returns:
        ``numerator / denominator`` multiplied by 100, rounded to the nearest
        whole number, and returned as a string with a ``"%"`` suffix – for
        example ``"8%"``.
    """

    return _calculate_percentage(numerator, denominator)


@_make_tool
def ratio_tool(numerator: float, denominator: float) -> float:
    """Return the raw ratio without percentage formatting.

    Args:
        numerator: The part value.
        denominator: The whole value (cannot be zero).
    Returns:
        The float result of ``numerator / denominator``.
    """

    return _ratio(numerator, denominator)


###############################################################################
# Public registry consumed by agent_runner.py                                #
###############################################################################

TOOLS = [
    list_segments_tool,
    list_metrics_tool,
    get_segment_id_tool,
    get_metric_id_tool,
    get_metric_value_tool,
    get_metric_value_by_name_tool,
    get_metric_across_segments_tool,
    calculate_percentage_tool,
    ratio_tool,
]
