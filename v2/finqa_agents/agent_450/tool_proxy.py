from __future__ import annotations

"""tool_proxy.py
-----------------
Wrap the *domain* functions implemented in ``tools_augmented.py`` with the
``@tool`` decorator provided by the *smolagents* library so that
``agent_runner.py`` can import a ready-to-use list named ``TOOLS``.

The wrappers do **not** add any new logic – they simply expose the existing
functions to the LLM agent in the structure that *smolagents* expects
(parameters + docstrings).
"""

from typing import List, Literal, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_derivative_metrics,
    get_specific_derivative_metric,
    get_fair_value_derivative_receivables,
    compare_two_numbers,
    get_segment_financial_metric,  # distraction / supplementary
)

###############################################################################
# Core tools needed to solve the task
###############################################################################


@_make_tool
def list_available_derivative_metrics_tool(year: int) -> List[str]:
    """Return all derivative *metric names* that exist for the given fiscal
    *year*.

    Args:
        year: Fiscal year (e.g. ``2018``).
    Returns:
        A list of derivative metric names available for that year.
    """

    return list_available_derivative_metrics(year)


@_make_tool
def get_specific_derivative_metric_tool(year: int, metric_name: str) -> float:
    """Fetch the numeric value (USD billions) for the requested derivative
    ``metric_name`` and ``year``.

    Args:
        year: Fiscal year (e.g. ``2017``).
        metric_name: Name of the metric (e.g. ``"fair_value_receivables"``).
    Returns:
        The metric's value expressed in USD billions.
    """

    return get_specific_derivative_metric(year, metric_name)


@_make_tool
def get_fair_value_derivative_receivables_tool(year: int) -> float:
    """Convenience wrapper that directly returns the *fair value of derivative
    receivables* for the specified fiscal year.

    Args:
        year: Fiscal year (e.g. ``2018``).
    Returns:
        Fair value of derivative receivables (USD billions).
    """

    return get_fair_value_derivative_receivables(year)


@_make_tool
def compare_two_numbers_tool(
    first: Union[int, float],
    second: Union[int, float],
) -> Literal["greater", "less", "equal"]:
    """Compare *first* vs *second* and return one of ``"greater"``,
    ``"less"`` or ``"equal"``.

    Args:
        first: First numeric value.
        second: Second numeric value.
    Returns:
        String indicating the comparison result.
    """

    return compare_two_numbers(first, second)

###############################################################################
# Distractor / supplementary tool – included for completeness
###############################################################################


@_make_tool
def get_segment_financial_metric_tool(segment_name: str, year: int, metric_name: str) -> float:
    """Return a financial metric (e.g. revenue) for a specific business
    ``segment_name`` in the indicated ``year``.

    This tool is *not* needed to answer the derivative-receivables question
    but is provided to mirror the environment described in the system prompt.

    Args:
        segment_name: Business segment (e.g. ``"Asset Management"``).
        year: Fiscal year (e.g. ``2019``).
        metric_name: Metric to retrieve (e.g. ``"revenue"``).
    Returns:
        The requested metric expressed in USD billions.
    """

    return get_segment_financial_metric(segment_name, year, metric_name)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_available_derivative_metrics_tool,
    get_specific_derivative_metric_tool,
    get_fair_value_derivative_receivables_tool,
    compare_two_numbers_tool,
    get_segment_financial_metric_tool,  # included to match prompt
]
