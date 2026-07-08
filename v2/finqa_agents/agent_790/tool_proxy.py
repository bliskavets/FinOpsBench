"""tool_proxy.py

Expose the high-level helpers defined in *tools_augmented.py* as **smolagents**
Tool objects so that `agent_runner.py` can import and use them via the global
`TOOLS` list.
"""
from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_years_with_data,
    list_categories_for_year,
    get_payment_amount,
    get_adjustment_amount,
    get_core_categories,
    compute_percentage,
)

###############################################################################
# Thin wrappers – each underlying helper is decorated with @_make_tool so that
# it becomes a `smolagents.Tool` object that an LLM can invoke at run-time.
###############################################################################


@_make_tool
def list_years_with_data_tool() -> List[int]:
    """Return every fiscal year for which *any* payment data exists in the DB."""

    return list_years_with_data()


@_make_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """Return all category names recorded for the specified fiscal year.

    Args:
        year: Fiscal year of interest (e.g. ``2013``).
    Returns:
        A list of category strings such as ``"deferred_acquisition_payments"``.
    """

    return list_categories_for_year(year)


@_make_tool
def get_payment_amount_tool(year: int, category_name: str) -> float:
    """Return the *payment* amount (in millions USD) for a year & category.

    Args:
        year: Fiscal year (e.g. ``2013``).
        category_name: Exact payment category (case-sensitive).
    Returns:
        Amount in millions of U.S. dollars.
    """

    return get_payment_amount(year, category_name)


@_make_tool
def get_adjustment_amount_tool(year: int, adjustment_type: str) -> float:
    """Return the adjustment amount (may be negative) for a given year.

    Args:
        year: Fiscal year (e.g. ``2013``).
        adjustment_type: Adjustment identifier, e.g. ``"cash_compensation_expense"``.
    Returns:
        Amount in millions of U.S. dollars.
    """

    return get_adjustment_amount(year, adjustment_type)


@_make_tool
def get_core_categories_tool() -> List[str]:
    """Return the list of category names flagged as *core* metrics in the DB."""

    return get_core_categories()


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Convert a ratio into a formatted percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        decimals: Number of decimal places to include (default ``1``).
    Returns:
        Percentage as a string, e.g. ``"56.8%"``.
    """

    return compute_percentage(part, whole, decimals)


###############################################################################
# Public export – this is what `agent_runner.py` expects to import.
###############################################################################

TOOLS = [
    list_years_with_data_tool,
    list_categories_for_year_tool,
    get_payment_amount_tool,
    get_adjustment_amount_tool,
    get_core_categories_tool,
    compute_percentage_tool,
]
