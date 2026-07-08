from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the *callable* tools that a `smolagents` ToolCallingAgent can invoke.
Each wrapper below relies on the corresponding helper from `tools_augmented.py`
and is decorated with `@_make_tool` so that *smolagents* can auto-generate the
JSON schemas required for structured tool-calling.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_property_categories,
    list_metric_names,
    list_available_years,
    get_metric_value,
    get_latest_metric_value,
    compute_ratio,
    compute_percentage_change,
)

###############################################################################
# Data-access helpers
###############################################################################


@_make_tool
def list_property_categories_tool() -> List[str]:
    """Return every property-category name stored in the synthetic database.

    Returns:
        List[str]: Alphabetically-sorted category names (e.g.,
            ``["call center", "switching centers", ...]``).
    """

    return list_property_categories()


@_make_tool
def list_metric_names_tool(category_name: str) -> List[str]:
    """List all metric names tracked for the specified *category*.

    Args:
        category_name (str): Property category to inspect (lookup is
            case-insensitive).

    Returns:
        List[str]: Metric identifiers such as ``["size_sqft", "approximate_number"]``.
    """

    return list_metric_names(category_name)


@_make_tool
def list_available_years_tool(category_name: str, metric_name: str) -> List[int]:
    """Return the fiscal years for which *metric_name* is available within *category*.

    Args:
        category_name (str): Property category (case-insensitive).
        metric_name  (str): Metric to query (e.g., ``"size_sqft"``).

    Returns:
        List[int]: Sorted list of years, e.g. ``[2015, 2016]``.
    """

    return list_available_years(category_name, metric_name)


@_make_tool
def get_metric_value_tool(category_name: str, year: int, metric_name: str) -> float:
    """Retrieve the numeric value of *metric_name* for *category* in *year*.

    Args:
        category_name (str): Property category (case-insensitive).
        year          (int): Fiscal year to fetch.
        metric_name   (str): Metric identifier.

    Returns:
        float: The metric's numeric value.
    """

    return get_metric_value(category_name, year, metric_name)


@_make_tool
def get_latest_metric_value_tool(category_name: str, metric_name: str) -> Dict[str, float]:
    """Return the most recent (year, value) pair for *metric_name* within *category*.

    Args:
        category_name (str): Property category (case-insensitive).
        metric_name   (str): Metric identifier.

    Returns:
        Dict[str, float]: ``{"year": <int>, "value": <float>}``.
    """

    return get_latest_metric_value(category_name, metric_name)

###############################################################################
# Numerical utilities
###############################################################################


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator* rounded to two decimals.

    Args:
        numerator   (float): Numerator of the ratio.
        denominator (float): Denominator of the ratio (must be non-zero).

    Returns:
        float: The ratio rounded to two decimal places.
    """

    return compute_ratio(numerator, denominator)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Initial value (must be non-zero).
        new_value (float): New value.

    Returns:
        float: Percentage change expressed as e.g. ``12.34`` meaning **12.34 %**.
    """

    return compute_percentage_change(old_value, new_value)

###############################################################################
# Master list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_property_categories_tool,
    list_metric_names_tool,
    list_available_years_tool,
    get_metric_value_tool,
    get_latest_metric_value_tool,
    compute_ratio_tool,
    compute_percentage_change_tool,
]
