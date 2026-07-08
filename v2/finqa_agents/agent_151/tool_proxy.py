from __future__ import annotations

"""tool_proxy.py – *smolagents* tool wrappers

This file re-exports the public helper functions defined in
``tools_augmented.py`` as *smolagents* tools so they can be called by the
LLM.  Each wrapper has a short, Google-style docstring because the
``smolagents`` docstring parser expects that format in order to build a JSON
schema for the function call.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years,
    list_guarantee_categories,
    list_guarantee_types,
    get_guarantee_balance,
    percentage_change,
    sum_guarantee_balances_by_category,
)

###############################################################################
# Wrapper functions – *ONLY* thin veneers over tools_augmented helpers
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year stored in the database."""

    return list_fiscal_years()


@_make_tool
def list_guarantee_categories_tool() -> List[str]:
    """Return all guarantee category names in alphabetical order."""

    return list_guarantee_categories()


@_make_tool
def list_guarantee_types_tool(category: Optional[str] = None) -> List[str]:
    """List guarantee types.

    Args:
        category: If provided, only guarantee types that belong to this
            category are returned. When *None* (default) all guarantee types
            are listed.

    Returns:
        A list of guarantee-type names.
    """

    return list_guarantee_types(category)


@_make_tool
def get_guarantee_balance_tool(guarantee_type: str, year: int) -> float:
    """Return the balance for a guarantee type in a given year.

    Args:
        guarantee_type: The guarantee type of interest (e.g., "stable value protection").
        year: Fiscal year (e.g., 2013).

    Returns:
        Balance expressed in **millions** of USD.
    """

    return get_guarantee_balance(guarantee_type, year)


@_make_tool
def percentage_change_tool(new_value: float, old_value: float, precision: int = 1) -> str:
    """Compute ((new − old) / old) × 100 and format as a percentage string.

    Args:
        new_value: The more recent value.
        old_value: The baseline (older) value.
        precision: Number of decimal places to keep (default 1).

    Returns:
        A percentage string, e.g. "-25.7%".
    """

    return percentage_change(new_value, old_value, precision=precision)


@_make_tool
def sum_guarantee_balances_by_category_tool(category: str, year: int) -> float:
    """Aggregate balances for all guarantees in a category during a given year.

    Args:
        category: Guarantee category to aggregate (e.g., "Off-Balance Sheet Guarantees").
        year: Fiscal year of interest.

    Returns:
        The total balance, in millions of USD, for the specified category/year.
    """

    return sum_guarantee_balances_by_category(category, year)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    list_guarantee_categories_tool,
    list_guarantee_types_tool,
    get_guarantee_balance_tool,
    percentage_change_tool,
    sum_guarantee_balances_by_category_tool,
]
