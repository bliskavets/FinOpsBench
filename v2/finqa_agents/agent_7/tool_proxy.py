from __future__ import annotations

"""tool_proxy.py
=================
This module exposes a list of *smolagents*-compatible tools so that
`agent_runner.py` can import and pass them to the `ToolCallingAgent`.

Every function below is a thin wrapper around the real implementation in
`tools_augmented.py`; the only purpose of the wrapper is to attach the
`@smolagents.tools.tool` decorator, which registers the function as a
tool that the LLM agent can discover and invoke at run-time.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Implementation helpers imported from the *real* tool library
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metrics_by_keyword,
    get_metric_id,
    get_amount_for_metric,
    calculate_percentage,
    list_metrics_in_category,
    get_average_amount_for_category,
)

# ---------------------------------------------------------------------------
# Wrapped tool functions (decorated)
# ---------------------------------------------------------------------------


@_make_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Return metric names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for inside metric names.
    Returns:
        A list of matching metric names sorted alphabetically.
    """

    return search_metrics_by_keyword(keyword)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Resolve *metric_name* to its internal identifier.

    Args:
        metric_name: Exact name of the metric as stored in the database
            (comparison is case-insensitive).
    Returns:
        Integer `metric_id` corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_amount_for_metric_tool(metric_id: int, fiscal_year: int) -> float:
    """Fetch the numeric amount for a metric in a given fiscal year.

    Args:
        metric_id: Identifier obtained via `get_metric_id`.
        fiscal_year: Four-digit fiscal year (e.g., 2019).
    Returns:
        Amount in *millions* of USD recorded for that metric/year.
    """

    return get_amount_for_metric(metric_id, fiscal_year)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, rounding: int = 1) -> str:
    """Compute `numerator / denominator × 100` with optional rounding.

    Args:
        numerator: Dividend in the percentage calculation.
        denominator: Divisor in the percentage calculation (cannot be zero).
        rounding: Number of decimal places to include (default: 1).
    Returns:
        String formatted like "63.6%".
    """

    return calculate_percentage(numerator, denominator, rounding)


# ----------------------------- Supplementary tools -------------------------

@_make_tool
def list_metrics_in_category_tool(category_name: str) -> List[str]:
    """List all metric names that belong to *category_name*.

    Args:
        category_name: Exact category title, e.g. "Cash-Flow Metrics".
    Returns:
        Alphabetically sorted list of metric names in that category.
    """

    return list_metrics_in_category(category_name)


@_make_tool
def get_average_amount_for_category_tool(category_name: str, fiscal_year: int) -> float:
    """Return the average amount across all metrics in a category/year.

    Primarily included as a distractor; not required for the main task but
    potentially useful for exploratory analysis.

    Args:
        category_name: Category to aggregate, case-insensitive.
        fiscal_year: Four-digit fiscal year.
    Returns:
        Average `amount_millions` value for the category/year combination.
    """

    return get_average_amount_for_category(category_name, fiscal_year)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    search_metrics_by_keyword_tool,
    get_metric_id_tool,
    get_amount_for_metric_tool,
    calculate_percentage_tool,
    list_metrics_in_category_tool,
    get_average_amount_for_category_tool,
]
