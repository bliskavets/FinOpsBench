from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *business-domain helpers* from ``tools_augmented.py`` as
*smolagents* compatible tools so that `agent_runner.py` can import and use
them.

Each helper is wrapped with the ``@_make_tool`` decorator which turns a plain
Python function into a *smolagents* `Tool` object whose signature and
Google-style docstring are automatically converted into a JSON-schema that the
LLM can understand.

The list `TOOLS` collected at the bottom is what `agent_runner.py` consumes.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_category_amount,
    list_child_categories,
    has_children,
    sum_category_children,
    list_top_level_categories,
    calculate_growth_rate,
    format_percentage,
    random_unrelated_fact,
)

###############################################################################
# Wrappers – one per helper                                                   #
###############################################################################


@_make_tool
def get_category_amount_tool(category: str, year: int) -> Union[int, float]:
    """Return the *direct* booked amount for a particular line-item & year.

    Args:
        category: Name of the expense line in snake_case (e.g.
            "research_and_development").
        year: Fiscal year to query (e.g. 2019).

    Returns:
        Numeric amount recorded for the given (category, year) pair.
    """

    return get_category_amount(category, year)


@_make_tool
def list_child_categories_tool(parent_category: str) -> List[str]:
    """List the **immediate** child categories that roll up to *parent_category*.

    Args:
        parent_category: Parent category name (snake_case).

    Returns:
        Alphabetically-sorted list of child category names.  Empty if none.
    """

    return list_child_categories(parent_category)


@_make_tool
def has_children_tool(category: str) -> bool:
    """Check whether *category* possesses at least one direct child.

    Args:
        category: Category name.

    Returns:
        ``True`` if children exist, else ``False``.
    """

    return has_children(category)


@_make_tool
def sum_category_children_tool(parent_category: str, year: int) -> Union[int, float]:
    """Aggregate amounts across all *direct* children for a given year.

    Args:
        parent_category: Parent category whose children will be summed.
        year: Fiscal year (e.g. 2019).

    Returns:
        Sum of the booked amounts of all direct children for *year*.
    """

    return sum_category_children(parent_category, year)


@_make_tool
def list_top_level_categories_tool() -> List[str]:
    """Return every category which has **no** parent in the hierarchy.

    Returns:
        Alphabetically-sorted list of root-level category names.
    """

    return list_top_level_categories()


@_make_tool
def calculate_growth_rate_tool(current_amount: float, previous_amount: float) -> float:
    """Compute the year-over-year growth rate between two numeric amounts.

    Args:
        current_amount: Amount for the current year.
        previous_amount: Amount for the previous year.

    Returns:
        Growth expressed as a decimal fraction (e.g. ``-0.075`` ⇒ −7.5 %).
    """

    return calculate_growth_rate(current_amount, previous_amount)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Convert a decimal growth value into a human-readable percentage string.

    Args:
        value: Growth in decimal form (e.g. -0.075).

    Returns:
        Percentage string with one decimal place and explicit sign, e.g.
        "-7.5%" or "+3.2%".
    """

    return format_percentage(value)


@_make_tool
def random_unrelated_fact_tool() -> str:
    """Return a randomly chosen factoid that is *irrelevant* to the task.

    Returns:
        A business-sounding but non-essential fact string.
    """

    return random_unrelated_fact()

###############################################################################
# Public list expected by agent_runner.py                                     #
###############################################################################

TOOLS = [
    get_category_amount_tool,
    list_child_categories_tool,
    has_children_tool,
    sum_category_children_tool,
    list_top_level_categories_tool,
    calculate_growth_rate_tool,
    format_percentage_tool,
    random_unrelated_fact_tool,
]
