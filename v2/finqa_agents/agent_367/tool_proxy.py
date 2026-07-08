from __future__ import annotations

"""Proxy layer that adapts the *raw* helpers in tools_augmented.py so they
can be consumed by HuggingFace’s *smolagents* library.  Each helper is wrapped
with the @_make_tool decorator which yields a "Tool" object exposing a JSON
schema – this is exactly what `agent_runner.py` expects via the TOOLS list.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    search_metrics,
    get_metric_value,
    get_metric_values,
    calculate_percent_change,
    get_revenue,
    get_diluted_net_income_available_for_common_shares,
    get_random_finance_quote,
)

# ---------------------------------------------------------------------------
# Wrap every helper so *smolagents* can introspect parameters / returns.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the finance database.

    Returns:
        A list of fiscal years in ascending order.
    """

    return list_available_years()


@_make_tool
def search_metrics_tool(keyword: str) -> List[Dict[str, Any]]:
    """Search metric *names* and *descriptions* for a keyword (case-insensitive).

    Args:
        keyword: Sub-string to look for.

    Returns:
        A list of dictionaries – each with keys ``metric_id``, ``name`` and
        ``description`` – matching the search.
    """

    return search_metrics(keyword)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Fetch a single numeric value for the given (metric_id, year).

    Args:
        metric_id: Primary-key of the metric in the DB.
        year: Fiscal year.

    Returns:
        Metric value expressed in thousands of USD.
    """

    return get_metric_value(metric_id, year)


@_make_tool
def get_metric_values_tool(metric_id: int, years: List[int]) -> Dict[int, float]:
    """Return metric values for multiple years in one call.

    Args:
        metric_id: Metric identifier.
        years: List of fiscal years to retrieve.

    Returns:
        Mapping ``{year: value}`` (values in thousands of USD).
    """

    return get_metric_values(metric_id, years)


@_make_tool
def calculate_percent_change_tool(previous_value: float, current_value: float) -> float:
    """Compute percent change using ``(previous − current) / current × 100``.

    Args:
        previous_value: The earlier period’s value.
        current_value: The later period’s value (denominator).

    Returns:
        Percent change as a float (e.g., 42.6).
    """

    return calculate_percent_change(previous_value, current_value)


# --------------------------- Distractor utilities ---------------------------


@_make_tool
def get_revenue_tool(year: int) -> float:
    """Return total revenues for the specified year (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Revenues in thousands of USD.
    """

    return get_revenue(year)


@_make_tool
def get_diluted_net_income_available_for_common_shares_tool(year: int) -> float:
    """Return *diluted* net income available for common shares (distractor).

    Args:
        year: Fiscal year.

    Returns:
        Diluted net income in thousands of USD.
    """

    return get_diluted_net_income_available_for_common_shares(year)


@_make_tool
def get_random_finance_quote_tool() -> str:
    """Return a random, motivational finance quote (irrelevant to the task).

    Returns:
        A random quote string.
    """

    return get_random_finance_quote()


# ---------------------------------------------------------------------------
# Public list exported for agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    search_metrics_tool,
    get_metric_value_tool,
    get_metric_values_tool,
    calculate_percent_change_tool,
    get_revenue_tool,
    get_diluted_net_income_available_for_common_shares_tool,
    get_random_finance_quote_tool,
]
