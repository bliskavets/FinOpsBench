from __future__ import annotations

"""tool_proxy.py

This module exposes the **exact same** callable tools that exist in
`tools_augmented.py`, but wrapped with the `@smolagents.tools.tool` decorator
so that HuggingFace’s *smolagents* library can introspect their signatures and
invoke them at run-time.  The list of tool objects is exported as the variable
`TOOLS`, which is what `agent_runner.py` imports.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic functions from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_gross_long_term_debt,
    list_debt_adjustments,
    get_debt_adjustment,
    get_derived_metric,
    compute_net_long_term_debt,
    calculate_percent_change,
    get_distraction_financial,
)

###############################################################################
# Thin wrappers that satisfy *smolagents* (every param appears in the docstring)
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return a sorted list of fiscal years for which debt data exists.

    Returns:
        List of four-digit fiscal years present in the database.
    """

    return list_available_years()


@_make_tool
def get_gross_long_term_debt_tool(year: int) -> float:
    """Gross (unadjusted) long-term debt for a given year.

    Args:
        year: Four-digit fiscal year (e.g., ``2013``).

    Returns:
        Debt amount in *millions* of USD.
    """

    return get_gross_long_term_debt(year)


@_make_tool
def list_debt_adjustments_tool(year: int) -> Dict[str, float]:
    """List every debt adjustment recorded for *year*.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Mapping ``{adjustment_type: amount}`` in millions of USD.
    """

    return list_debt_adjustments(year)


@_make_tool
def get_debt_adjustment_tool(year: int, adjustment_type: str) -> float:
    """Retrieve a single adjustment amount.

    Args:
        year: Fiscal year.
        adjustment_type: Adjustment kind (e.g., ``"unamortized_discount"``).

    Returns:
        Adjustment amount in millions of USD.
    """

    return get_debt_adjustment(year, adjustment_type)


@_make_tool
def get_derived_metric_tool(year: int, metric_name: str) -> float:
    """Fetch a pre-calculated derived metric value.

    Args:
        year: Fiscal year.
        metric_name: Metric name like ``"lt_debt_net_of_discounts"``.

    Returns:
        Metric value in millions of USD.
    """

    return get_derived_metric(year, metric_name)


@_make_tool
def compute_net_long_term_debt_tool(year: int) -> float:
    """Compute long-term debt net of unamortized discounts for *year*.

    Internally performs ``gross + adjustment('unamortized_discount')``.

    Args:
        year: Fiscal year.

    Returns:
        Net long-term debt in millions of USD.
    """

    return compute_net_long_term_debt(year)


@_make_tool
def calculate_percent_change_tool(old_value: float, new_value: float) -> float:
    """Calculate percentage change from *old_value* → *new_value*.

    Args:
        old_value: Starting numeric value.
        new_value: Ending numeric value.

    Returns:
        Percent change computed as ``(new − old) / old × 100``.
    """

    return calculate_percent_change(old_value, new_value)


# A deliberate distraction tool – included for parity with the underlying set.
@_make_tool
def get_distraction_financial_tool(year: int, line_item: str) -> float:
    """Return a noisy, *irrelevant* financial line-item value.

    Args:
        year: Fiscal year.
        line_item: Name of the distraction line item (e.g., ``"goodwill"``).

    Returns:
        Amount in millions of USD.
    """

    return get_distraction_financial(year, line_item)


# ---------------------------------------------------------------------------
# Export the list of tool objects *in the exact order* we choose to expose them
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    get_gross_long_term_debt_tool,
    list_debt_adjustments_tool,
    get_debt_adjustment_tool,
    get_derived_metric_tool,
    compute_net_long_term_debt_tool,
    calculate_percent_change_tool,
    get_distraction_financial_tool,
]

__all__ = ["TOOLS"]