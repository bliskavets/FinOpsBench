from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Thin wrapper that exposes the low-level helpers defined in *tools_augmented.py*
through the `@tool` decorator shipped with HuggingFace’s *smolagents* library.
The wrappers are required because *smolagents* expects every callable tool to
be decorated so that it can auto-generate the JSON schemas for arguments &
return-values at runtime.

Only the light wrappers live here; the real business logic remains in
*tools_augmented.py*.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific helpers (actual implementation lives in tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metric_ids,
    get_metric_name,
    get_metric_value,
    compute_ratio,
    list_metrics_by_category,
    top_metrics_for_year,
    compute_delta,
)

###############################################################################
#                                 WRAPPERS                                    #
###############################################################################

@_make_tool
def search_metric_ids_tool(name_query: str) -> List[int]:
    """Return *metric_id* values whose stored metric name contains *name_query*.

    Args:
        name_query: Sub-string to match against metric names (case-insensitive).
    Returns:
        List of integer metric_id values matching the query.
    """
    return search_metric_ids(name_query)


@_make_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Resolve *metric_id* to its canonical metric name.

    Args:
        metric_id: Numeric identifier of the metric.
    Returns:
        Canonical metric name associated with *metric_id*.
    """
    return get_metric_name(metric_id)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value for a metric in a given fiscal year.

    Args:
        metric_id: Identifier of the metric.
        year: Fiscal year (e.g., 2009).
    Returns:
        Numeric value stored for *(metric_id, year)*.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute *numerator / denominator* rounded to *precision* decimal places.

    Args:
        numerator: Dividend.
        denominator: Divisor.
        precision: Number of decimal places (default 2).
    Returns:
        Rounded ratio.
    """
    return compute_ratio(numerator, denominator, precision)


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[Tuple[int, str]]:
    """List all metrics that belong to a particular *category*.

    Args:
        category: Category label (e.g., "repurchase reserve").
    Returns:
        List of tuples ``(metric_id, metric_name)``.
    """
    return list_metrics_by_category(category)


@_make_tool
def top_metrics_for_year_tool(year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* metrics with the highest absolute values for *year*.

    Args:
        year: Fiscal year of interest.
        n: Number of top metrics to return (default 5).
    Returns:
        List of tuples ``(metric_name, absolute_value)`` sorted descending.
    """
    return top_metrics_for_year(year, n)


@_make_tool
def compute_delta_tool(metric_id: int, year_start: int, year_end: int) -> float:
    """Return value(year_end) − value(year_start) for the specified metric.

    Args:
        metric_id: Identifier of the metric.
        year_start: Starting year.
        year_end: Ending year.
    Returns:
        Difference between the two yearly values.
    """
    return compute_delta(metric_id, year_start, year_end)

###############################################################################
#                              TOOL REGISTRY                                  #
###############################################################################

TOOLS = [
    search_metric_ids_tool,
    get_metric_name_tool,
    get_metric_value_tool,
    compute_ratio_tool,
    list_metrics_by_category_tool,
    top_metrics_for_year_tool,
    compute_delta_tool,
]

# Shorthand so that `from tool_proxy import *` only exports what’s needed
__all__ = [
    "search_metric_ids_tool",
    "get_metric_name_tool",
    "get_metric_value_tool",
    "compute_ratio_tool",
    "list_metrics_by_category_tool",
    "top_metrics_for_year_tool",
    "compute_delta_tool",
    "TOOLS",
]