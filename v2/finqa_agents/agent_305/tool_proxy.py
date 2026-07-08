from __future__ import annotations

"""tool_proxy.py – exposes the database helper functions as *smolagents* tools.

This file is imported by *agent_runner.py*.  It re-exports the finance-domain
helpers contained in *tools_augmented.py* as Tool objects that the
`smolagents` library can call through the @_make_tool decorator.
"""

from typing import List

from tools_augmented import (
    list_categories,
    get_primary_liquidity_category,
    list_items_for_category,
    get_years_with_data,
    get_amount_for_item_year,
    compute_percentage,
    # – Distractors
    list_debt_items,
    get_company_policy_titles,
)

from smolagents.tools import tool as _make_tool

###############################################################################
#                          CORE (task-relevant) TOOLS                        #
###############################################################################


@_make_tool
def list_categories_tool() -> List[str]:
    """Return all balance-sheet categories defined in the synthetic DB."""

    return list_categories()


@_make_tool
def get_primary_liquidity_category_tool() -> str:
    """Return the canonical category that groups cash-and-cash-equivalent items."""

    return get_primary_liquidity_category()


@_make_tool
def list_items_for_category_tool(category: str) -> List[str]:
    """List all item names that belong to *category*.

    Args:
        category: Name of a balance-sheet category (e.g. ``"liquidity"``).

    Returns:
        A list of item names that fall under the supplied category.
    """

    return list_items_for_category(category)


@_make_tool
def get_years_with_data_tool(item_name: str) -> List[int]:
    """Return fiscal years for which a numeric amount exists for *item_name*.

    Args:
        item_name: Exact balance-sheet item (e.g. ``"long-term debt"``).

    Returns:
        List of 4-digit years that have stored values.
    """

    return get_years_with_data(item_name)


@_make_tool
def get_amount_for_item_year_tool(item_name: str, year: int) -> float:
    """Retrieve the amount (in millions USD) for *item_name* in *year*.

    Args:
        item_name: Balance-sheet item to query.
        year: Fiscal year of interest.

    Returns:
        Amount recorded for the item/year combination (float, millions USD).
    """

    return get_amount_for_item_year(item_name, year)


@_make_tool
def compute_percentage_tool(current: float, previous: float) -> str:
    """Compute what percentage *current* represents of *previous*.

    Args:
        current: Current (numerator) value.
        previous: Baseline (denominator) value.

    Returns:
        Percentage string rounded to one decimal place, suffixed with '%'.
    """

    return compute_percentage(current, previous)

###############################################################################
#                        DISTRACTOR / NON-ESSENTIAL TOOLS                    #
###############################################################################


@_make_tool
def list_debt_items_tool() -> List[str]:
    """Return names of all balance-sheet items categorised as debt.

    Provided mainly as a distraction – not required for the correct answer.
    """

    return list_debt_items()


@_make_tool
def get_company_policy_titles_tool(revision_year: int) -> List[str]:
    """Return titles of company policies revised in *revision_year*.

    Args:
        revision_year: Year whose policy revisions are requested.

    Returns:
        List of policy titles (strings).
    """

    return get_company_policy_titles(revision_year)

###############################################################################
#                               TOOL REGISTRY                                #
###############################################################################

TOOLS = [
    list_categories_tool,
    get_primary_liquidity_category_tool,
    list_items_for_category_tool,
    get_years_with_data_tool,
    get_amount_for_item_year_tool,
    compute_percentage_tool,
    # – distractors
    list_debt_items_tool,
    get_company_policy_titles_tool,
]