from __future__ import annotations

"""tool_proxy.py
This module exposes *smolagents*-compatible Tool objects that wrap the helper
functions defined in tools_augmented.py.  The agent_runner.py script simply
imports the list `TOOLS` from this file and passes it to smolagents’
ToolCallingAgent.

Each wrapper is decorated with `@smolagents.tools.tool`, which converts the
python callable into a Tool object that contains the JSON-schema metadata the
framework needs at runtime.
"""

from typing import List, Dict, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_categories,
    list_categories_by_group,
    get_beginning_balance,
    get_ending_balance,
    get_category_balances,
    compute_net_change_for_category,
    sum_balances,
    get_group_aggregate,
    list_available_years,
)

###############################################################################
# Tool wrappers
###############################################################################

@_make_tool
def list_all_categories_tool(year: Optional[int] = None) -> List[str]:
    """Return every derivative category that has at least one balance entry.

    Args:
        year (int, optional): If supplied, restrict the list to categories that
            have data for *that* fiscal year (e.g. ``2013``).  If omitted, the
            list spans all years contained in the database.

    Returns:
        List[str]: Sorted list of category names.
    """
    return list_all_categories(year)


@_make_tool
def list_categories_by_group_tool(grouping: str, year: Optional[int] = None) -> List[str]:
    """List categories whose ``grouping`` column equals *grouping*.

    Args:
        grouping (str): Textual label in the ``grouping`` column, e.g.
            ``"derivative_component"`` or ``"other"`` (case-insensitive).
        year (int, optional): When provided, only categories that have data for
            *that* year are returned; otherwise the list is year-agnostic.

    Returns:
        List[str]: Category names satisfying the filters, sorted A→Z.
    """
    return list_categories_by_group(grouping, year)


@_make_tool
def get_beginning_balance_tool(category: str, year: int) -> float:
    """Fetch the beginning-of-year Level-3 balance (in millions of USD).

    Args:
        category (str): The derivative category whose balance you want (e.g.
            ``"credit"``).
        year (int): Fiscal year of interest.

    Returns:
        float: Beginning-of-year balance, expressed in millions.
    """
    return get_beginning_balance(category, year)


@_make_tool
def get_ending_balance_tool(category: str, year: int) -> float:
    """Fetch the end-of-year Level-3 balance (in millions of USD).

    Args:
        category (str): The derivative category whose balance you want.
        year (int): Fiscal year of interest.

    Returns:
        float: End-of-year balance, expressed in millions.
    """
    return get_ending_balance(category, year)


@_make_tool
def get_category_balances_tool(category: str, year: int) -> Dict[str, float]:
    """Return *both* beginning and ending balances for one category/year.

    Args:
        category (str): The derivative category (e.g. ``"equities"``).
        year (int): Fiscal year.

    Returns:
        Dict[str, float]: Mapping ``{"beginning": x, "ending": y}`` where each
        value is expressed in millions of USD.
    """
    return get_category_balances(category, year)


@_make_tool
def compute_net_change_for_category_tool(category: str, year: int) -> float:
    """Convenience helper – ending minus beginning for a single category.

    Args:
        category (str): The derivative category.
        year (int): Fiscal year.

    Returns:
        float: Net change (ending − beginning) in millions of USD.
    """
    return compute_net_change_for_category(category, year)


@_make_tool
def sum_balances_tool(categories: List[str], year: int) -> Tuple[float, float]:
    """Aggregate balances over multiple categories.

    Args:
        categories (List[str]): List of category names to aggregate.
        year (int): Fiscal year.

    Returns:
        Tuple[float, float]: ``(sum_beginning, sum_ending)`` – both expressed
        in millions of USD.
    """
    return sum_balances(categories, year)


@_make_tool
def get_group_aggregate_tool(grouping: str, year: int) -> Dict[str, float]:
    """Aggregate balances for every category whose grouping equals *grouping*.

    Args:
        grouping (str): Group label, such as ``"derivative_component"``.
        year (int): Fiscal year.

    Returns:
        Dict[str, float]: Mapping with keys ``"beginning"`` and ``"ending"``
        summarising the aggregated balances (millions USD).
    """
    return get_group_aggregate(grouping, year)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Enumerate every fiscal year for which any data exists.

    Returns:
        List[int]: Sorted list of year numbers, e.g. ``[2012, 2013, 2014]``.
    """
    return list_available_years()

###############################################################################
# Public tool list expected by agent_runner.py
###############################################################################

TOOLS = [
    list_all_categories_tool,
    list_categories_by_group_tool,
    get_beginning_balance_tool,
    get_ending_balance_tool,
    get_category_balances_tool,
    compute_net_change_for_category_tool,
    sum_balances_tool,
    get_group_aggregate_tool,
    list_available_years_tool,
]
