from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions implemented in ``tools_augmented.py`` as
*smolagents* tools so that they can be called by the
``ToolCallingAgent`` instantiated inside *agent_runner.py*.

The SmolAgents ``@tool`` decorator validates each wrapped function’s
docstring when building an OpenAI-compatible JSON schema.  Therefore **each
argument must be explicitly documented in an ``Args:`` section** (or the
library will raise a ``DocstringParsingException``).  The wrappers below are
pure pass-throughs that satisfy this requirement.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_categories,
    get_items_in_category,
    search_expense_items,
    get_expense_value,
    compute_ratio_between_items,
    get_cash_flow_value,  # deliberate distraction tool
)

###############################################################################
# Tool wrappers – each includes complete Google-style docstrings so that      #
# SmolAgents can parse the parameter descriptions without errors.            #
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every distinct expense *category* stored in the database.

    Args:
        None
    Returns:
        A list of unique category names sorted alphabetically (case as
        recorded in the DB).
    """

    return list_all_categories()


@_make_tool
def get_items_in_category_tool(category: str) -> List[str]:
    """List every expense item that belongs to a specific category.

    Args:
        category: Name of the category to inspect (case-insensitive).
    Returns:
        A list of expense-item names tagged with *category*, ordered
        alphabetically (case-insensitive sort).
    """

    return get_items_in_category(category)


@_make_tool
def search_expense_items_tool(keyword: str) -> List[str]:
    """Perform a fuzzy search over expense-item names.

    Args:
        keyword: Sub-string that must appear (case-insensitive) somewhere in
                  the expense-item name.
    Returns:
        A list of matching expense-item names sorted alphabetically.
    """

    return search_expense_items(keyword)


@_make_tool
def get_expense_value_tool(item_name: str, year: int) -> float:
    """Fetch the numeric value (in millions USD) for one expense item.

    Args:
        item_name: Exact name of the expense item whose value is required.
        year:      Fiscal year (e.g. ``2015``).
    Returns:
        The recorded numeric value (signed) expressed in millions of USD.
    """

    return get_expense_value(item_name, year)


@_make_tool
def compute_ratio_between_items_tool(
    numerator_item: str,
    denominator_item: str,
    year: int,
    absolute_denominator: bool = True,
) -> float:
    """Compute *numerator_item / denominator_item* for a given fiscal year.

    Args:
        numerator_item:       Expense item used as the numerator in the ratio.
        denominator_item:     Expense item used as the denominator in the
                               ratio.
        year:                 Fiscal year for which to calculate the ratio.
        absolute_denominator: If ``True`` (default) the denominator’s absolute
                              value is used – handy when the denominator is
                              stored as a negative number.
    Returns:
        The calculated ratio expressed as a floating-point number.
    """

    return compute_ratio_between_items(
        numerator_item,
        denominator_item,
        year,
        absolute_denominator,
    )


@_make_tool
def get_cash_flow_value_tool(line_item: str, year: int) -> float:
    """Retrieve a cash-flow figure (mostly a red-herring for the agent).

    Args:
        line_item: Name of the cash-flow line item (case-insensitive).
        year:      Fiscal year of interest.
    Returns:
        The cash-flow amount (millions USD).
    Raises:
        ValueError: If the requested line/year combination is not present in
                    the database.
    """

    value = get_cash_flow_value(line_item, year)
    if value is None:
        raise ValueError(f"No cash-flow data for '{line_item}' in {year}.")
    return value


###############################################################################
# Export list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_all_categories_tool,
    get_items_in_category_tool,
    search_expense_items_tool,
    get_expense_value_tool,
    compute_ratio_between_items_tool,
    get_cash_flow_value_tool,  # distraction
]
