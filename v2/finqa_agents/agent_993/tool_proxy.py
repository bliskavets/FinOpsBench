from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes a list called ``TOOLS`` which contains the
`smolagents`-compatible tool wrappers that the evaluation harness
(`agent_runner.py`) will import.  Each wrapper is produced via the
``@smolagents.tools.tool`` decorator so that the *smolagents* runtime can
build the appropriate JSON-schema for structured tool calling.

The business logic lives in *tools_augmented.py*; we simply wrap those
functions and surface them to the LLM agent.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_liability_categories,
    list_liability_metrics,
    get_available_years,
    get_liability_amount,
    get_total_liability_for_year,
    get_category_breakdown_for_year,
    compute_percentage_change,
    round_to_whole_percent,
)

###############################################################################
#                      Thin wrappers around domain helpers                    #
###############################################################################


@_make_tool
def list_liability_categories_tool() -> List[str]:
    """Return every liability category name stored in the database."""
    return list_liability_categories()


@_make_tool
def list_liability_metrics_tool() -> List[str]:
    """Return every liability metric name present in the database."""
    return list_liability_metrics()


@_make_tool
def get_available_years_tool() -> List[int]:
    """Return all calendar years for which *any* liability data exist."""
    return get_available_years()


@_make_tool
def get_liability_amount_tool(year: int, category: str, metric: str) -> float:
    """Fetch the monetary amount (in millions of USD) for the specified record.

    Args:
        year: Calendar year of interest (e.g., ``2018``).
        category: Liability category name (e.g., ``"sales_return_rebate_discount"``).
        metric: Liability metric name (e.g., ``"end_of_year"``).

    Returns:
        Amount in millions of U.S. dollars matching the inputs.
    """
    return get_liability_amount(year, category, metric)


@_make_tool
def get_total_liability_for_year_tool(year: int) -> float:
    """Return the *sum* of liability amounts across all categories & metrics for one year.

    Args:
        year: Calendar year (e.g., ``2017``).

    Returns:
        Aggregate liability (millions USD) for the requested year.
    """
    return get_total_liability_for_year(year)


@_make_tool
def get_category_breakdown_for_year_tool(year: int) -> Dict[str, float]:
    """Return a mapping: category ➜ aggregated amount for the given year.

    Args:
        year: Calendar year to analyse.

    Returns:
        Dictionary whose keys are category names and values are amounts (millions USD).
    """
    return get_category_breakdown_for_year(year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percent change from ``old_value`` to ``new_value``.

    Args:
        new_value: The later value.
        old_value: The earlier / baseline value.

    Returns:
        Percentage change expressed as a float (e.g., ``12.0`` for 12 %).
    """
    return compute_percentage_change(new_value, old_value)


@_make_tool
def round_to_whole_percent_tool(value: float) -> int:
    """Round a floating-point percentage to the nearest whole percent.

    Args:
        value: Percentage expressed as a float (e.g., ``11.7``).

    Returns:
        Whole-number percentage (e.g., ``12``).
    """
    return round_to_whole_percent(value)


###############################################################################
# Public export consumed by agent_runner.py                                   #
###############################################################################

TOOLS = [
    list_liability_categories_tool,
    list_liability_metrics_tool,
    get_available_years_tool,
    get_liability_amount_tool,
    get_total_liability_for_year_tool,
    get_category_breakdown_for_year_tool,
    compute_percentage_change_tool,
    round_to_whole_percent_tool,
]