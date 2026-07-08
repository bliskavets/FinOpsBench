from __future__ import annotations

"""tool_proxy.py – exposes the *tools_augmented.py* helpers as callable
functions compatible with Hugging-Face’s *smolagents* library.  Every function
is wrapped with the ``@smolagents.tools.tool`` decorator and its docstring
includes full *Args* / *Returns* sections so that *smolagents* can build a
valid JSON-schema for function-calling.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helpers from the augmented synthetic toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_reports_for_year,
    is_report_consolidated,
    list_metric_names,
    get_metric_value,
    get_weighted_average_coupon,
    get_effective_avg_after_swaps,
    compute_difference,
    # –– decoys -------------------------------------------------------------
    get_average_duration,
    get_weighted_avg_coupon_local_currency,
    get_effective_avg_before_swaps,
)

# ---------------------------------------------------------------------------
# Core tools – sufficient to solve the task
# ---------------------------------------------------------------------------


@_make_tool
def get_reports_for_year_tool(year: int, consolidated_only: bool = False) -> List[Dict[str, Any]]:
    """Return all financial *reports* for a particular fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2012``).
        consolidated_only: When ``True`` the result list is filtered so that
            only consolidated-entity reports are returned.

    Returns:
        A list where each element is a ``dict`` with keys ``id``, ``entity``
        and ``is_consolidated``.
    """

    return get_reports_for_year(year, consolidated_only)


@_make_tool
def is_report_consolidated_tool(report_id: int) -> bool:
    """Determine whether the specified report is consolidated.

    Args:
        report_id: Primary-key identifier of the report whose status is being
            queried.

    Returns:
        ``True`` if the report is consolidated, otherwise ``False``.
    """

    return is_report_consolidated(report_id)


@_make_tool
def list_metric_names_tool() -> List[str]:
    """List all metric names present in the *metrics* dictionary table.

    Returns:
        Alphabetically-sorted list of metric names (strings).
    """

    return list_metric_names()


@_make_tool
def get_metric_value_tool(report_id: int, metric_name: str) -> float:
    """Fetch a specific numeric *metric* for the given report.

    Args:
        report_id: Identifier of the report that contains the metric.
        metric_name: Exact metric name, e.g. ``"weighted_avg_coupon"``.

    Returns:
        The metric value as a ``float``.
    """

    return get_metric_value(report_id, metric_name)


@_make_tool
def get_weighted_average_coupon_tool(report_id: int) -> float:
    """Return the *weighted-average coupon* for a chosen report.

    Args:
        report_id: Identifier (primary key) of the report whose coupon rate is
            required.

    Returns:
        Weighted-average coupon rate expressed as a percentage (``float``).
    """

    return get_weighted_average_coupon(report_id)


@_make_tool
def get_effective_avg_after_swaps_tool(report_id: int) -> float:
    """Return the *effective average borrowing rate after swaps* for a report.

    Args:
        report_id: Identifier of the financial report.

    Returns:
        Effective average borrowing rate (percentage as ``float``).
    """

    return get_effective_avg_after_swaps(report_id)


@_make_tool
def compute_difference_tool(higher_rate: float, lower_rate: float) -> float:
    """Compute ``higher_rate − lower_rate`` rounded to one decimal place.

    Args:
        higher_rate: The larger of the two rates (percentage value).
        lower_rate: The smaller of the two rates (percentage value).

    Returns:
        Positive difference rounded to one decimal place as a ``float``.
    """

    return compute_difference(higher_rate, lower_rate)

# ---------------------------------------------------------------------------
# Supplementary / decoy tools – included for environmental parity
# ---------------------------------------------------------------------------


@_make_tool
def get_average_duration_tool(report_id: int) -> float:
    """Return the *average_duration* metric – **irrelevant to the main task**.

    Args:
        report_id: Identifier of the report.

    Returns:
        Average duration value (``float``).
    """

    return get_average_duration(report_id)


@_make_tool
def get_weighted_avg_coupon_local_currency_tool(report_id: int) -> float:
    """Return the coupon rate expressed in *local currency* (decoy helper).

    Args:
        report_id: Identifier of the report.

    Returns:
        Coupon rate in local currency as a ``float``.
    """

    return get_weighted_avg_coupon_local_currency(report_id)


@_make_tool
def get_effective_avg_before_swaps_tool(report_id: int) -> float:
    """Return the borrowing rate *before* swaps – a distracting metric.

    Args:
        report_id: Identifier of the report.

    Returns:
        Borrowing rate before swaps (percentage as ``float``).
    """

    return get_effective_avg_before_swaps(report_id)

# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools
    get_reports_for_year_tool,
    is_report_consolidated_tool,
    list_metric_names_tool,
    get_metric_value_tool,
    get_weighted_average_coupon_tool,
    get_effective_avg_after_swaps_tool,
    compute_difference_tool,
    # Decoys / supplementary
    get_average_duration_tool,
    get_weighted_avg_coupon_local_currency_tool,
    get_effective_avg_before_swaps_tool,
]
