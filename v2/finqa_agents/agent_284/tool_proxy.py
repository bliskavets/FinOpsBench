from __future__ import annotations

"""tool_proxy.py
This module exposes the finance-domain helper functions contained in
*tools_augmented.py* as *smolagents*-compatible tools so that they can be
used by an LLM through the ToolCallingAgent interface.

Each public callable in *TOOLS* is wrapped with the ``@tool`` decorator from
``smolagents.tools``.  The wrapper merely forwards the call to the underlying
implementation found in *tools_augmented.py* while providing a clear docstring
so that *smolagents* can auto-generate an appropriate JSON schema for every
function.
"""

from typing import List, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific implementations (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_metrics,
    list_available_years,
    get_year_id,
    get_metric_id,
    get_metric_value_by_ids,
    get_metric_value,
    calculate_percentage_change,
    get_dummy_metric_alpha,   # distractor
    convert_to_basis_points,  # distractor
)

###############################################################################
# Tool wrappers – the only purpose of these functions is to provide metadata
# for smolagents; they simply delegate to the real implementation.
###############################################################################

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name stored in the synthetic finance database.

    Returns:
        List[str]: Alphabetically–sorted list of metric names.
    """
    return list_available_metrics()


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which data exists in the database.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. ``[2010, 2011, …]``).
    """
    return list_available_years()


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a fiscal year into its internal ``year_id``.

    Args:
        year (int): Fiscal year of interest (e.g. ``2012``).

    Returns:
        int: Internal identifier used in the database for the supplied year.
    """
    return get_year_id(year)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a metric name to its internal ``metric_id``.

    Args:
        metric_name (str): Exact name of the metric (case-insensitive), e.g.
            ``"fair_value_per_share"``.

    Returns:
        int: Internal identifier corresponding to the metric name.
    """
    return get_metric_id(metric_name)


@_make_tool
def get_metric_value_by_ids_tool(year_id: int, metric_id: int) -> float:
    """Retrieve the numeric value stored for a given *(year_id, metric_id)*.

    Args:
        year_id (int): Identifier for the fiscal year.
        metric_id (int): Identifier for the financial metric.

    Returns:
        float: Numeric value stored in the database for the pair.
    """
    return get_metric_value_by_ids(year_id, metric_id)


@_make_tool
def get_metric_value_tool(year: int, metric_name: str) -> float:
    """Convenience helper wrapping the multi-step lookup in one call.

    Args:
        year (int): Fiscal year (e.g. ``2013``).
        metric_name (str): Name of the metric (e.g. ``"fair_value_per_share"``).

    Returns:
        float: Numeric value of the requested metric for the specified year.
    """
    return get_metric_value(year, metric_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Starting value.
        new_value (float): Ending value.

    Returns:
        str: Percentage change rounded to the nearest whole percent with a
        percent sign (e.g. ``"-19%"``).
    """
    return calculate_percentage_change(old_value, new_value)


# -------------------------- Distractor utilities --------------------------- #

@_make_tool
def get_dummy_metric_alpha_tool(year: int) -> float:
    """Return the synthetic *dummy_metric_alpha* for a given year.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Irrelevant dummy value; included to enlarge the action space.
    """
    return get_dummy_metric_alpha(year)


@_make_tool
def convert_to_basis_points_tool(percentage_value: float) -> float:
    """Convert a percentage to basis points (1% → 100 bps).

    Args:
        percentage_value (float): Percentage value to convert (e.g. ``1.5``).

    Returns:
        float: Corresponding value in basis points (e.g. ``150.0``).
    """
    return convert_to_basis_points(percentage_value)


# ---------------------------------------------------------------------------
# List of all tool objects that the agent_runner expects to import.
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_metrics_tool,
    list_available_years_tool,
    get_year_id_tool,
    get_metric_id_tool,
    get_metric_value_by_ids_tool,
    get_metric_value_tool,
    calculate_percentage_change_tool,
    get_dummy_metric_alpha_tool,      # distractor
    convert_to_basis_points_tool,     # distractor
]

__all__ = ["TOOLS"]