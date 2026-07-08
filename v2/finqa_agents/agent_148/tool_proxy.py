from __future__ import annotations

"""tool_proxy.py
A thin *adapter* layer that exposes the helpers living in `tools_augmented.py`
through the `@tool` decorator expected by HuggingFace's *smolagents* package.
The resulting list `TOOLS` is imported by `agent_runner.py` and therefore must
contain *callable* objects decorated with `@tool` so that the agent can invoke
them via function-calling.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# Domain helpers ----------------------------------------------------------------
from tools_augmented import (
    get_metric_value,
    compute_absolute_growth,
    get_yoy_variance,
    calculate_percentage,
    list_all_metrics,
    get_quarterly_variance,
    get_variance_breakdown,
)

###############################################################################
#  Wrapped tools (one wrapper per underlying helper)                          #
###############################################################################

@_make_tool
def get_metric_value_tool(year: str, metric_name: str) -> float:  # noqa: D401
    """Return the stored numeric value for a metric in a given fiscal year.

    Args:
        year: Four-digit fiscal year, e.g. ``"2010"``.
        metric_name: Name of the metric such as ``"net_revenue"``.

    Returns:
        The metric value as a float (unit: millions of USD).
    """
    return get_metric_value(year, metric_name)


@_make_tool
def compute_absolute_growth_tool(start_year: str, end_year: str, metric_name: str) -> float:
    """Compute *absolute* growth for a metric between two fiscal years.

    Growth is defined as ``value(end_year) − value(start_year)``.

    Args:
        start_year: Base year, e.g. ``"2009"``.
        end_year: Comparison year, e.g. ``"2010"``.
        metric_name: Metric to analyse (for instance ``"net_revenue"``).

    Returns:
        Absolute growth (millions of USD).
    """
    return compute_absolute_growth(start_year, end_year, metric_name)


@_make_tool
def get_yoy_variance_tool(metric_name: str) -> float:
    """Return the *Year-over-Year* variance amount for a specified metric.

    Args:
        metric_name: Metric whose YoY variance is requested, e.g. ``"net_wholesale_revenue"``.

    Returns:
        YoY variance amount (millions of USD) as stored in the database.
    """
    return get_yoy_variance(metric_name)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Format ``part / whole`` as a percentage string.

    Args:
        part: Numerator of the calculation.
        whole: Denominator of the calculation.
        precision: Number of decimal places to include (default: 1).

    Returns:
        Percentage string suffixed with ``"%"`` – e.g. ``"42.1%"``.
    """
    return calculate_percentage(part, whole, precision)


# ----------------------- supplementary / distraction tools --------------------

@_make_tool
def list_all_metrics_tool() -> List[str]:
    """List *all* metric names present in the internal database.

    Returns:
        A list of metric names.
    """
    return list_all_metrics()


@_make_tool
def get_quarterly_variance_tool(metric_name: str) -> float:
    """Return the *Quarter-over-Quarter* variance for a metric (mostly noise).

    Args:
        metric_name: Metric whose QoQ variance is requested.

    Returns:
        QoQ variance amount (millions of USD).
    """
    return get_quarterly_variance(metric_name)


@_make_tool
def get_variance_breakdown_tool(metric_name: str) -> List[Tuple[str, float]]:
    """Return detailed (component, amount) breakdown of a metric's variance.

    Args:
        metric_name: Target metric (e.g. ``"net_wholesale_revenue"``).

    Returns:
        List of tuples where each tuple contains a component name and its
        contribution (millions of USD).
    """
    return get_variance_breakdown(metric_name)


###############################################################################
# Public tool registry --------------------------------------------------------
###############################################################################

TOOLS = [
    get_metric_value_tool,
    compute_absolute_growth_tool,
    get_yoy_variance_tool,
    calculate_percentage_tool,
    list_all_metrics_tool,
    get_quarterly_variance_tool,
    get_variance_breakdown_tool,
]
