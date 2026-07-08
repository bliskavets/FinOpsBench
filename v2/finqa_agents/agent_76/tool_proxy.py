from __future__ import annotations
"""tool_proxy.py
Expose the finance-domain helper functions in *tools_augmented.py* as
`smolagents` tools so that `agent_runner.py` can import them.

Every wrapper is decorated with `@_make_tool`, and the docstrings follow the
format expected by *smolagents* (i.e. they include an "Args:" section that
describes **every** parameter plus a "Returns:" section).  Omitting these
sections causes `smolagents` to raise a `DocstringParsingException`, so be
pedantic here!
"""
from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_recurring_category_names,
    list_nonrecurring_category_names,
    get_category_expenditure,
    sum_amounts,
    calculate_percentage_change,
    random_nonrecurring_category,
)

###############################################################################
# Wrapper functions – surfaced to the LLM
###############################################################################


@_make_tool
def list_recurring_category_names_tool() -> List[str]:
    """Return the names of all *recurring* capital-expenditure categories.

    Args:
        None
    Returns:
        A list of category names (strings) that are flagged as *recurring* in
        the finance database.
    """

    return list_recurring_category_names()


@_make_tool
def list_nonrecurring_category_names_tool() -> List[str]:
    """Return the names of all *non-recurring* capital-expenditure categories.

    Mostly a distraction for the current task.

    Args:
        None
    Returns:
        A list of category names (strings) that are *not* flagged as recurring
        in the finance database.
    """

    return list_nonrecurring_category_names()


@_make_tool
def get_category_expenditure_tool(category_name: str, year: int) -> int:
    """Return the spend (in thousands of USD) for a category in a given year.

    Args:
        category_name: Exact category name as returned by the list-category
            tools.
        year: Four-digit calendar year (e.g. ``2007``).
    Returns:
        Integer amount *in thousands of dollars* spent for the requested
        category & year.
    """

    return get_category_expenditure(category_name, year)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of *amounts*.

    Args:
        amounts: A list of integers, each representing an amount in thousands
            of dollars.
    Returns:
        The integer sum of the supplied amounts (thousands of dollars).
    """

    return sum_amounts(amounts)


@_make_tool
def calculate_percentage_change_tool(old_value: int | float, new_value: int | float) -> str:
    """Compute and format the percent change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value (denominator).
        new_value: New numeric value (numerator).
    Returns:
        A string like ``"3.5%"`` rounded to one decimal place.
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def random_nonrecurring_category_tool() -> str:
    """Return the name of a random non-recurring expenditure category.

    This is a decoy tool — unlikely to be useful for the optimal plan.

    Args:
        None
    Returns:
        The name of a randomly selected non-recurring category.
    """

    return random_nonrecurring_category()

###############################################################################
# List of tool objects that `agent_runner.py` imports
###############################################################################

TOOLS = [
    list_recurring_category_names_tool,
    list_nonrecurring_category_names_tool,
    get_category_expenditure_tool,
    sum_amounts_tool,
    calculate_percentage_change_tool,
    random_nonrecurring_category_tool,
]
