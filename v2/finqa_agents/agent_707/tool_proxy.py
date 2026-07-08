from __future__ import annotations

"""tool_proxy.py – exposes the database helper functions found in
*tools_augmented.py* as *smolagents* compatible tools so that
*agent_runner.py* can import them via the TOOLS variable.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Under-the-hood business-logic functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_metric_names,
    get_raw_metric_amount,
    sum_metric_adjustments,
    get_final_metric_amount,
    calculate_percentage_change,
    total_outstanding_financial_guarantees,
    list_open_legal_cases,
)

###############################################################################
#                           ═══  TOOL WRAPPERS  ═══                           #
###############################################################################


@_make_tool
def list_lease_metric_names_tool() -> List[str]:
    """Return every metric name stored in the lease-metrics catalogue.

    Returns:
        Alphabetically sorted list of metric names.
    """

    return list_lease_metric_names()


@_make_tool
def get_raw_metric_amount_tool(year: int, metric_name: str) -> float:
    """Retrieve the *un-adjusted* amount recorded for the given metric & year.

    Args:
        year: Fiscal year (e.g. 2006).
        metric_name: Exact metric label (case-insensitive).
    Returns:
        Amount in millions of USD.
    """

    return get_raw_metric_amount(year, metric_name)


@_make_tool
def sum_metric_adjustments_tool(year: int, metric_name: str) -> float:
    """Return the net sum of all row-level adjustments for a metric/year.

    Args:
        year: Fiscal year.
        metric_name: Lease-metric name as stored in the DB.
    Returns:
        Net adjustment value (could be positive, negative, or zero).
    """

    return sum_metric_adjustments(year, metric_name)


@_make_tool
def get_final_metric_amount_tool(year: int, metric_name: str) -> float:
    """Return the fully-adjusted amount (= raw + adjustments) for the metric.

    Args:
        year: Fiscal year.
        metric_name: Lease-metric name.
    Returns:
        Final amount in millions of USD.
    """

    return get_final_metric_amount(year, metric_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*, rounded 1-dp.

    Args:
        old_value: Baseline figure.
        new_value: Comparison figure.
    Returns:
        Percentage change rounded to one decimal place.
    """

    return calculate_percentage_change(old_value, new_value)


# --------------------------- Distraction tools -----------------------------

@_make_tool
def total_outstanding_financial_guarantees_tool() -> float:
    """Return the aggregate USD amount of all financial guarantees issued."""

    return total_outstanding_financial_guarantees()


@_make_tool
def list_open_legal_cases_tool() -> List[Dict[str, str]]:
    """Return basic information about legal cases currently marked as *open*."""

    return list_open_legal_cases()


###############################################################################
#                              ═══  EXPORTS  ═══                             #
###############################################################################

TOOLS = [
    list_lease_metric_names_tool,
    get_raw_metric_amount_tool,
    sum_metric_adjustments_tool,
    get_final_metric_amount_tool,
    calculate_percentage_change_tool,
    total_outstanding_financial_guarantees_tool,
    list_open_legal_cases_tool,
]
