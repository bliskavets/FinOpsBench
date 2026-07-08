from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *domain* helper functions found in ``tools_augmented.py`` as
smolagents-compatible tools.  The agent_runner.py script simply imports a
variable called ``TOOLS`` from this module, therefore we:
    1. import the underlying python functions that do the real work;
    2. decorate thin wrappers around them with ``@_make_tool`` so that
       *smolagents* can automatically derive the JSON schema;
    3. collect the wrapped callables into the exported list ``TOOLS``.

Only **lightweight wrappers** are introduced so there is no duplication of the
business logic – all heavy lifting remains in ``tools_augmented.py``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_segments,
    list_metrics_for_segment,
    list_years_for_metric,
    get_metric_value,
    calculate_growth_rate,
    get_metric_dict_for_year,
)

###############################################################################
# Thin wrappers – just to give smolagents clean type-hints & docstrings
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return every business-segment name contained in the finance database.

    Returns:
        List[str]: Alphabetically-sorted list of segment names, e.g.
        ["Aeronautics", "Space", ...].
    """
    return list_segments()


@_make_tool
def list_metrics_for_segment_tool(segment_name: str) -> List[str]:
    """List all metric names available for a given business segment.

    Args:
        segment_name (str): Exact segment name such as "Aeronautics".

    Returns:
        List[str]: Metric names (e.g. "operating_profit", "net_sales", …) in
        alphabetical order.
    """
    return list_metrics_for_segment(segment_name)


@_make_tool
def list_years_for_metric_tool(segment_name: str, metric_name: str) -> List[int]:
    """Return the fiscal years for which a particular metric exists.

    Args:
        segment_name (str): Segment name.
        metric_name  (str): Metric name.

    Returns:
        List[int]: Sorted list of available years.  Raises if no data exist.
    """
    return list_years_for_metric(segment_name, metric_name)


@_make_tool
def get_metric_value_tool(segment_name: str, metric_name: str, year: int) -> float:
    """Retrieve the numeric value of a metric for a given year.

    Args:
        segment_name (str): Segment name.
        metric_name  (str): Metric name.
        year         (int): Fiscal year.

    Returns:
        float: The stored value.
    """
    return get_metric_value(segment_name, metric_name, year)


@_make_tool
def calculate_growth_rate_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage growth from *old_value* to *new_value*.

    Args:
        old_value (float): Initial value (denominator).
        new_value (float): Subsequent value (numerator).

    Returns:
        float: Growth rate rounded to one decimal place, e.g. 8.6
    """
    return calculate_growth_rate(old_value, new_value)


# Convenience / exploration helper – not necessary for optimal plan but handy.
@_make_tool
def get_metric_dict_for_year_tool(segment_name: str, year: int) -> Dict[str, float]:
    """Return a mapping {metric_name -> value} for one segment in one year.

    Args:
        segment_name (str): Segment name.
        year         (int): Fiscal year.

    Returns:
        Dict[str, float]: Metric-to-value dictionary.
    """
    return get_metric_dict_for_year(segment_name, year)

###############################################################################
# Public export – the agent_runner.py file will import this list directly.
###############################################################################

TOOLS = [
    list_segments_tool,
    list_metrics_for_segment_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    calculate_growth_rate_tool,
    get_metric_dict_for_year_tool,
]
