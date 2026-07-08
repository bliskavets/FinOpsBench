from __future__ import annotations

# ---------------------------------------------------------------------------
# This module exposes the *exact* same public helpers as tools_augmented.py
# but wrapped with the `@tool` decorator so that smolagents can discover and
# invoke them via function calling.  The decorated callables are gathered in
# the TOOLS list which agent_runner.py expects to import.
# ---------------------------------------------------------------------------
from typing import List

from smolagents.tools import tool as _make_tool

# Domain-specific helpers ----------------------------------------------------
from tools_augmented import (
    list_segments,
    list_years_with_backlog,
    get_monthly_backlog,
    average,
    list_financial_metrics,
    get_metric_value,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################

@_make_tool
def list_segments_tool() -> List[str]:
    """Return the names of all business segments stored in the finance DB.

    Returns:
        List[str]: Alphabetically sorted segment names (e.g., ["Aeronautics", …]).
    """
    return list_segments()


@_make_tool
def list_years_with_backlog_tool(segment_name: str) -> List[int]:
    """List calendar years that contain a December backlog entry for a segment.

    Args:
        segment_name: Human-readable business segment name (e.g., "Aeronautics").

    Returns:
        List[int]: Years for which a month-12 backlog value exists for the segment.
    """
    return list_years_with_backlog(segment_name)


@_make_tool
def get_monthly_backlog_tool(segment_name: str, year: int, month: int) -> int:
    """Return the backlog (in millions) for a given segment/year/month.

    Args:
        segment_name: Business segment name (e.g., "Aeronautics").
        year: Calendar year (e.g., 2014).
        month: Calendar month from **1** (January) to **12** (December).

    Returns:
        int: Backlog value in millions of USD for the specified period.
    """
    return get_monthly_backlog(segment_name, year, month)


@_make_tool
def average_tool(values: List[int]) -> float:
    """Compute the arithmetic mean of the supplied integer values.

    Args:
        values: Non-empty list of integers.

    Returns:
        float: Arithmetic average of *values*.
    """
    return average(values)

###############################################################################
# Distraction / supplementary tools – not needed for optimal reasoning path   #
###############################################################################

@_make_tool
def list_financial_metrics_tool() -> List[str]:
    """Return the names of generic financial metrics stored in the database.

    Returns:
        List[str]: Metric names, e.g., ["net_sales", "operating_profit", …].
    """
    return list_financial_metrics()


@_make_tool
def get_metric_value_tool(metric_name: str, segment_name: str, year: int) -> int:
    """Retrieve a value for an arbitrary financial metric (decoy helper).

    Args:
        metric_name: The metric to fetch (e.g., "net_sales").
        segment_name: Business segment name.
        year: Calendar year.

    Returns:
        int: The requested metric value (units depend on metric).
    """
    return get_metric_value(metric_name, segment_name, year)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_segments_tool,
    list_years_with_backlog_tool,
    get_monthly_backlog_tool,
    average_tool,
    # Supplementary / distraction helpers
    list_financial_metrics_tool,
    get_metric_value_tool,
]
