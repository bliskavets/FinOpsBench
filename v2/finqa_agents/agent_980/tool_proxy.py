from __future__ import annotations

"""tool_proxy.py
=================
This file exposes the callable tools that a *smolagents* `ToolCallingAgent`
will employ during reasoning.  Every function in `tools_augmented.py` that an
LLM might need is wrapped here with the `@_make_tool` decorator so that
smolagents can auto-generate the JSON schemas required for function calling.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *actual* business-logic implementations
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id as _get_metric_id_impl,
    list_reports as _list_reports_impl,
    get_line_item_amount as _get_line_item_amount_impl,
    get_annual_metric_amount as _get_annual_metric_amount_impl,
    calculate_percentage_change as _calculate_percentage_change_impl,
    format_percentage as _format_percentage_impl,
    list_metrics_by_category as _list_metrics_by_category_impl,
    get_random_financial_fact as _get_random_financial_fact_impl,
)

###############################################################################
# Primary tools                                                               #
###############################################################################

@_make_tool
def get_metric_id(metric_name: str) -> int:  # noqa: D401
    """Return the *metric_id* corresponding to a human-readable metric name.

    Args:
        metric_name: Name of the metric (case-insensitive).

    Returns:
        The integer identifier used inside the database.
    """

    return _get_metric_id_impl(metric_name)


@_make_tool
def list_reports(year: int, report_type: Optional[str] = None) -> List[int]:  # noqa: D401
    """List report IDs that were filed in a given calendar year.

    Args:
        year: Calendar year (e.g., 2017).
        report_type: Filter by report type (e.g., "10-K").  If *None*, all report
            types for that year are returned.

    Returns:
        A list of integer report IDs.
    """

    return _list_reports_impl(year, report_type)


@_make_tool
def get_line_item_amount(report_id: int, metric_id: int) -> float:  # noqa: D401
    """Retrieve the numeric amount recorded for a specific (report, metric) pair.

    Args:
        report_id: Identifier of the report (from *list_reports*).
        metric_id: Identifier of the metric (from *get_metric_id*).

    Returns:
        Amount in USD-thousands.
    """

    return _get_line_item_amount_impl(report_id, metric_id)


@_make_tool
def get_annual_metric_amount(year: int, metric_name: str) -> float:  # noqa: D401
    """Return the amount for *metric_name* in the annual 10-K of the given year.

    This helper resolves the metric ID, finds the single 10-K filing and pulls
    the line-item amount.

    Args:
        year: Calendar year (e.g., 2016).
        metric_name: Human-readable metric name.

    Returns:
        Amount recorded (USD-thousands).
    """

    return _get_annual_metric_amount_impl(year, metric_name)


@_make_tool
def calculate_percentage_change(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute the percentage change from *old_value* to *new_value*.

    Formula: ``(new − old) / old × 100``

    Args:
        old_value: Baseline numeric value.
        new_value: Updated numeric value.

    Returns:
        Percentage change (positive for increase, negative for decrease).
    """

    return _calculate_percentage_change_impl(old_value, new_value)


@_make_tool
def format_percentage(value: float, decimals: int = 3) -> str:  # noqa: D401
    """Format a float as a percentage string with a trailing "%" sign.

    Args:
        value: Numeric value to format.
        decimals: Number of decimal places (default = 3).

    Returns:
        A percentage string, e.g. "9.235%".
    """

    return _format_percentage_impl(value, decimals)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################

@_make_tool
def list_metrics_by_category(category: str) -> List[str]:  # noqa: D401
    """Return all metric names that belong to a particular category label.

    Args:
        category: Category label (e.g., "interest").

    Returns:
        List of metric names.
    """

    return _list_metrics_by_category_impl(category)


@_make_tool
def get_random_financial_fact(year: int) -> Dict[str, Any]:  # noqa: D401
    """Return a random (metric, amount) fact for the specified year.

    Args:
        year: Calendar year.

    Returns:
        Dictionary with keys ``{"metric": str, "amount": float}``.
    """

    return _get_random_financial_fact_impl(year)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py                                     
# ---------------------------------------------------------------------------

TOOLS = [
    get_metric_id,
    list_reports,
    get_line_item_amount,
    get_annual_metric_amount,
    calculate_percentage_change,
    format_percentage,
    list_metrics_by_category,
    get_random_financial_fact,
]
