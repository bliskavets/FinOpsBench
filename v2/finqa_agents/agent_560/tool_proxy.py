from __future__ import annotations

"""tool_proxy.py – exposes the finance-domain helpers to *smolagents*

This module merely re-exports the domain-specific helpers contained in
``tools_augmented.py`` as smolagents-compatible *tool* objects.  The
`agent_runner.py` script imports the variable ``TOOLS`` defined here and wires
it into a ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_metrics_in_category as _list_metrics_in_category,
    get_metric_value_for_year as _get_metric_value_for_year,
    compute_sum as _compute_sum,
    compute_percent_change as _compute_percent_change,
    get_metric_description as _get_metric_description,
)

###############################################################################
# Thin wrappers – each decorated with @_make_tool so that *smolagents* can
# recognise and register them automatically.
###############################################################################


@_make_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """Return the metric *codes* that belong to a specified category.

    Args:
        category_name: Name of the category whose metric codes are requested
            (e.g. "intangibles_2014_net_components").

    Returns:
        A list of metric codes linked to the category.
    """
    return _list_metrics_in_category(category_name)


@_make_tool
def get_metric_value_for_year_tool(metric_code: str, year: int) -> Optional[float]:
    """Fetch the numeric *value* for a metric in a particular fiscal year.

    Args:
        metric_code: Unique identifier of the metric (e.g. "goodwill").
        year: Fiscal year of interest (e.g. 2008).

    Returns:
        The recorded value, or ``None`` if the metric/year pair is absent.
    """
    return _get_metric_value_for_year(metric_code, year)


@_make_tool
def compute_sum_tool(numbers: List[float]) -> float:
    """Compute the arithmetic sum of a list of numbers.

    Args:
        numbers: Sequence of numeric values to be added.
    Returns:
        The total of the input numbers (``0.0`` for an empty list).
    """
    return _compute_sum(numbers)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value (denominator).
        new_value: Subsequent value (numerator).

    Returns:
        Signed percentage change (positive for increase, negative for decrease).
    """
    return _compute_percent_change(old_value, new_value)


@_make_tool
def get_metric_description_tool(metric_code: str) -> Optional[str]:
    """Return a short human-readable description for a metric code.

    Args:
        metric_code: Code whose description is requested.

    Returns:
        The description string, or ``None`` when unavailable.
    """
    return _get_metric_description(metric_code)


# ---------------------------------------------------------------------------
# Public list of tools consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_metrics_in_category_tool,
    get_metric_value_for_year_tool,
    compute_sum_tool,
    compute_percent_change_tool,
    get_metric_description_tool,
]
