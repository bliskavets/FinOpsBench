from __future__ import annotations

"""tool_proxy.py
=================
Expose the *augmented* financial-domain helpers found in ``tools_augmented.py``
as smolagents-compatible tools so that ``agent_runner.py`` can import and use
them.

Each public helper in ``tools_augmented.py`` is wrapped with the
``@smolagents.tools.tool`` decorator.  The decorated callables are collected in
``TOOLS`` – the single export consumed by *agent_runner.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_rent_categories,
    get_category_id,
    list_years_for_category,
    get_rent_amount_by_year_and_category,
    sum_amounts,
    get_misc_financial_metric,
    calculate_average_metric,
)

###############################################################################
# Primary tools (required to solve the target task)
###############################################################################

@_make_tool
def list_rent_categories_tool() -> List[str]:
    """Return all rent-category names stored in the synthetic database.

    Returns:
        List[str]: Human-readable category names (e.g. ``["base", "percentage", ...]``).
    """
    return list_rent_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal numeric identifier for *category_name*.

    Args:
        category_name (str): A rent category such as ``"percentage"``.

    Returns:
        int: Primary-key ID that represents the category inside the DB.
    """
    return get_category_id(category_name)


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List fiscal years that contain data for *category_name*.

    Args:
        category_name (str): Rent category to inspect (e.g. ``"percentage"``).

    Returns:
        List[int]: Years, sorted in descending order.
    """
    return list_years_for_category(category_name)


@_make_tool
def get_rent_amount_by_year_and_category_tool(year: int, category_name: str) -> int:
    """Retrieve the amount (in *thousands* of USD) for a given year & category.

    Args:
        year (int): Fiscal year (e.g., 2002).
        category_name (str): Rent category (e.g., ``"percentage"``).

    Returns:
        int: Amount expressed in thousands of dollars.
    """
    return get_rent_amount_by_year_and_category(year, category_name)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of all integers in *amounts*.

    Args:
        amounts (List[int]): Individual figures already in thousands of dollars.

    Returns:
        int: Combined total.
    """
    return sum_amounts(amounts)

###############################################################################
# Supplemental / distraction tools (not needed for the optimal solution)
###############################################################################

@_make_tool
def get_misc_financial_metric_tool(year: int, metric: str) -> float:
    """Return an arbitrary miscellaneous financial metric (noise tool).

    Args:
        year (int): Fiscal year (e.g., 2005).
        metric (str): Metric name such as ``"EBITDA"``.

    Returns:
        float: The stored metric value.
    """
    return get_misc_financial_metric(year, metric)


@_make_tool
def calculate_average_metric_tool(metric: str, start_year: int, end_year: int) -> float:
    """Calculate the average *metric* value over a year range (noise tool).

    Args:
        metric (str): Metric name (e.g., ``"EBITDA"``).
        start_year (int): First year in range (inclusive).
        end_year (int): Last year in range (inclusive).

    Returns:
        float: Average metric value across the span.
    """
    return calculate_average_metric(metric, start_year, end_year)

###############################################################################
# The list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_rent_categories_tool,
    get_category_id_tool,
    list_years_for_category_tool,
    get_rent_amount_by_year_and_category_tool,
    sum_amounts_tool,
    # distractions
    get_misc_financial_metric_tool,
    calculate_average_metric_tool,
]
