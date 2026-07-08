from __future__ import annotations

"""tool_proxy.py
=================
This module exposes the domain-specific functions defined in *tools_augmented.py*
through the `@_make_tool` wrapper expected by HuggingFace **smolagents**.  The
wrapped callables are gathered in the list variable `TOOLS`, which is imported
by *agent_runner.py* to build a `ToolCallingAgent`.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    year_to_internal_id,
    list_metric_types,
    metric_name_to_id,
    get_share_metric_by_ids,
    compute_change,
    # distractions – still exposed so the set mirrors the public registry
    get_stock_options_granted,
    get_treasury_shares_repurchased,
)

###############################################################################
# Core tools – required for the optimal reasoning chain
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which *any* share-metric data exists.

    Returns:
        List[int]: A sorted list such as ``[2003, 2004, 2005, …]``.
    """

    return list_available_years()


@_make_tool
def year_to_internal_id_tool(year: int) -> int:
    """Convert a human-readable calendar year into the internal primary-key.

    Args:
        year (int): Calendar year, for example ``2006``.

    Returns:
        int: Internal ``year_id`` referring to the supplied year.
    """

    return year_to_internal_id(year)


@_make_tool
def list_metric_types_tool() -> List[str]:
    """List all share-count metric names present in the database.

    Returns:
        List[str]: Names like ``["basic", "diluted", "dilutive_effect"]``.
    """

    return list_metric_types()


@_make_tool
def metric_name_to_id_tool(metric_name: str) -> int:
    """Translate a metric name (e.g. ``"diluted"``) to its internal identifier.

    Args:
        metric_name (str): The metric name of interest.

    Returns:
        int: Internal ``metric_type_id`` corresponding to ``metric_name``.
    """

    return metric_name_to_id(metric_name)


@_make_tool
def get_share_metric_by_ids_tool(year_id: int, metric_type_id: int) -> float:
    """Retrieve the numeric value for a share-count metric.

    Args:
        year_id (int): Internal identifier for the fiscal year.
        metric_type_id (int): Internal identifier for the metric type.

    Returns:
        float: Metric value (in millions of shares).
    """

    return get_share_metric_by_ids(year_id, metric_type_id)


@_make_tool
def compute_change_tool(start_value: float, end_value: float) -> float:
    """Compute *end_value – start_value* rounded to one decimal place.

    Args:
        start_value (float): The starting numeric value.
        end_value (float): The ending numeric value.

    Returns:
        float: Difference, rounded to one decimal.
    """

    return compute_change(start_value, end_value)

###############################################################################
# Distraction / supplementary tools – not required for the main answer
###############################################################################


@_make_tool
def get_stock_options_granted_tool(year: int) -> float:
    """Return the quantity of employee stock-option shares granted in a year.

    Args:
        year (int): Calendar year.

    Returns:
        float: Shares granted (millions).
    """

    return get_stock_options_granted(year)


@_make_tool
def get_treasury_shares_repurchased_tool(year: int) -> float:
    """Return treasury shares repurchased during the specified year.

    Args:
        year (int): Calendar year.

    Returns:
        float: Shares repurchased (millions).
    """

    return get_treasury_shares_repurchased(year)

###############################################################################
# Registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_available_years_tool,
    year_to_internal_id_tool,
    list_metric_types_tool,
    metric_name_to_id_tool,
    get_share_metric_by_ids_tool,
    compute_change_tool,
    # distractions – keep the list identical to the one in tools_augmented.py
    get_stock_options_granted_tool,
    get_treasury_shares_repurchased_tool,
]
