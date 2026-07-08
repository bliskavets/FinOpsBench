from __future__ import annotations

"""tool_proxy.py

Exposes the domain-specific helpers from tools_augmented.py as *smolagents* tools
so that agent_runner.py can import and use them via the TOOLS list.
"""

from typing import List

from tools_augmented import (
    list_available_metrics,
    list_years_for_metric,
    get_metric_value,
    list_cash_conversion_cycle_components,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Thin wrappers – each helper is wrapped with @_make_tool so the smol-agents
# runtime can recognise and invoke it.
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name present in the synthetic finance database."""

    return list_available_metrics()


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """Return the fiscal years that have data for *metric_name*.

    Args:
        metric_name: Exact metric name, e.g. "DSO".
    Returns:
        Sorted list of years (ints).
    """

    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_value_tool(metric_name: str, year: int) -> float:
    """Return the numeric value (in days) of *metric_name* for *year*.

    Args:
        metric_name: Metric to retrieve, e.g. "DPO".
        year:        Fiscal year, such as 2017.
    Returns:
        The metric's value expressed in **days**.
    """

    return get_metric_value(metric_name, year)


@_make_tool
def list_cash_conversion_cycle_components_tool() -> List[str]:
    """Return the canonical CCC component metrics: ["DSO", "DIO", "DPO"]."""

    return list_cash_conversion_cycle_components()


###############################################################################
# Export the list of Tool objects to be imported by agent_runner.py
###############################################################################

TOOLS = [
    list_available_metrics_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    list_cash_conversion_cycle_components_tool,
]
