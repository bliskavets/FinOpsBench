from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------
This module exposes the tools that *smolagents* will be allowed to call while
solving the synthetic–finance question.  Each callable coming from
``tools_augmented.py`` is wrapped with the ``@_make_tool`` decorator so that
smolagents can automatically build a JSON-schema for it.

The wrapped callables are gathered into the ``TOOLS`` list which is imported
by ``agent_runner.py``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    fetch_segment_id,
    fetch_metric_id,
    get_metric_value,
    get_metric_value_by_name,
    compute_operating_income_return,
    calculate_ratio,
    list_available_metrics,
    get_operating_margin_direct,
)

###############################################################################
#  Wrap every public function from tools_augmented.py                         #
###############################################################################


@_make_tool
def fetch_segment_id_tool(segment_name: str) -> int:
    """Return the internal numeric ID for a business segment.

    Args:
        segment_name: Exact (case-insensitive) segment name, e.g.
            "performance and applied coatings".

    Returns:
        Integer ID used inside the synthetic database.
    """

    return fetch_segment_id(segment_name)


@_make_tool
def fetch_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric ID of a financial metric.

    Args:
        metric_name: Metric name such as ``net_sales`` or ``segment_income``.

    Returns:
        Integer identifier of the metric.
    """

    return fetch_metric_id(metric_name)


@_make_tool
def get_metric_value_tool(segment_id: int, metric_id: int, year: int) -> float:
    """Retrieve a metric value (in millions) for a segment / metric / year.

    Args:
        segment_id: ID obtained via ``fetch_segment_id_tool``.
        metric_id: ID obtained via ``fetch_metric_id_tool``.
        year: Fiscal year (e.g., 2005).

    Returns:
        Numeric metric value expressed in *millions*.
    """

    return get_metric_value(segment_id, metric_id, year)


@_make_tool
def get_metric_value_by_name_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Convenience wrapper that fetches a metric value using *names* only.

    Args:
        segment_name: Business segment name (case-insensitive).
        metric_name: Metric name (case-insensitive).
        year: Fiscal year.

    Returns:
        Metric value in millions.
    """

    return get_metric_value_by_name(segment_name, metric_name, year)


@_make_tool
def compute_operating_income_return_tool(net_sales_millions: float, segment_income_millions: float) -> float:
    """Compute operating income return (margin) as a percentage.

    Args:
        net_sales_millions: Net sales in millions.
        segment_income_millions: Segment income (operating income) in millions.

    Returns:
        Margin in percent (e.g., 17.4 represents 17.4%).
    """

    return compute_operating_income_return(net_sales_millions, segment_income_millions)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Generic percentage helper (numerator / denominator * 100).

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must not be zero).

    Returns:
        Resulting percentage value.
    """

    return calculate_ratio(numerator, denominator)


@_make_tool
def list_available_metrics_tool(segment_name: str, year: int) -> List[str]:
    """List all metric names stored for a segment in the given year.

    Args:
        segment_name: Segment name (case-insensitive).
        year: Fiscal year.

    Returns:
        A list of metric names present for the specified segment/year.
    """

    return list_available_metrics(segment_name, year)


@_make_tool
def get_operating_margin_direct_tool(segment_name: str, year: int) -> float:
    """Fetch the pre-computed *operating_margin* metric if stored.

    Args:
        segment_name: Business segment name.
        year: Fiscal year.

    Returns:
        Operating margin percentage if present; raises otherwise.
    """

    return get_operating_margin_direct(segment_name, year)


###############################################################################
#  Export for agent_runner.py                                                 #
###############################################################################

TOOLS = [
    fetch_segment_id_tool,
    fetch_metric_id_tool,
    get_metric_value_tool,
    get_metric_value_by_name_tool,
    compute_operating_income_return_tool,
    calculate_ratio_tool,
    list_available_metrics_tool,
    get_operating_margin_direct_tool,
]
