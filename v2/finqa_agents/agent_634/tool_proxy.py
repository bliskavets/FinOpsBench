from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A *smolagents* compatible wrapper that exposes the augmented finance-database
helpers as callable tools.  The symbols exported in the ``TOOLS`` list are the
exact tools expected by *agent_runner.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_expense_categories,
    get_years_with_expense_for_category,
    get_expense_for_category_year,
    get_total_expense_for_year,
    get_top_expense_category_for_year,
)

# ---------------------------------------------------------------------------
# Core tool wrappers – each underlying helper function is wrapped with
# `@_make_tool` so that *smolagents* can auto-generate the JSON schemas that
# enable structured tool calling inside LLM conversations.
# ---------------------------------------------------------------------------


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return every expense category name stored in the finance database.

    Returns:
        List[str]: Sorted list of category names, e.g., ["Rent", "Utilities", …].
    """

    return list_expense_categories()


@_make_tool
def get_years_with_expense_for_category_tool(category_name: str) -> List[int]:
    """List fiscal years in which *category_name* has at least one expense record.

    Args:
        category_name: Exact category name to query (e.g., "Rent").

    Returns:
        List[int]: Sorted list of fiscal years that have data for the category.
    """

    return get_years_with_expense_for_category(category_name)


@_make_tool
def get_expense_for_category_year_tool(category_name: str, year: int) -> float:
    """Return total booked amount (in millions) for *category_name* in *year*.

    Args:
        category_name: Category to query (e.g., "Rent").
        year: Fiscal year (e.g., 2012).

    Returns:
        float: Total expense in millions of USD.
    """

    return get_expense_for_category_year(category_name, year)


@_make_tool
def get_total_expense_for_year_tool(year: int) -> float:
    """Return combined spending across *all* categories for the given fiscal year.

    Args:
        year: Fiscal year (e.g., 2013).

    Returns:
        float: Total expense in millions of USD across all categories.
    """

    return get_total_expense_for_year(year)


@_make_tool
def get_top_expense_category_for_year_tool(year: int) -> str:
    """Return the category with the highest spend in the specified fiscal year.

    Args:
        year: Fiscal year (e.g., 2014).

    Returns:
        str: Category name that incurred the highest total expense that year.
    """

    return get_top_expense_category_for_year(year)


# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_expense_categories_tool,
    get_years_with_expense_for_category_tool,
    get_expense_for_category_year_tool,
    get_total_expense_for_year_tool,
    get_top_expense_category_for_year_tool,
]
