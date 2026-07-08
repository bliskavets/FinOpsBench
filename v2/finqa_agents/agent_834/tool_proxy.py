from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This file exposes the domain-specific helper functions found in
``tools_augmented.py`` as *smolagents* tools so that they can be consumed by
``agent_runner.py`` (which simply imports the variable ``TOOLS`` defined
below).

Each wrapper function is decorated with ``@_make_tool`` which – at import
-time – converts it into an *smolagents.tools.Tool* object (while still being
callable like the underlying Python function).  The wrappers do nothing more
than forward the call to the corresponding implementation in
``tools_augmented`` but they contain concise docstrings so that *smolagents*
can automatically derive JSON schemas for tool-calling LLMs.
"""

from typing import Dict, List

from tools_augmented import (
    list_years,
    get_recurring_categories,
    get_non_recurring_categories,
    get_amount_for_category,
    get_recurring_expenditures_for_year,
    get_total_recurring_expenditure_for_year,
    get_total_non_recurring_expenditure_for_year,
)

# The decorator is provided by *smolagents*.  Importing it at module import
# time is fine because `agent_runner.py` will only run in an environment where
# smolagents is available.
from smolagents.tools import tool as _make_tool  # type: ignore

###############################################################################
#                          Wrapper functions                                  #
###############################################################################

@_make_tool
def list_years_tool() -> List[int]:
    """Return all fiscal years present in the dataset (ascending order).

    Returns:
        List of fiscal years, e.g. ``[2004, 2005, 2006, ...]``.
    """
    return list_years()


@_make_tool
def get_recurring_categories_tool() -> List[str]:
    """Return the names of expenditure categories flagged as *recurring*.

    Returns:
        List of category names.
    """
    return get_recurring_categories()


@_make_tool
def get_non_recurring_categories_tool() -> List[str]:
    """Return the names of expenditure categories flagged as *non-recurring*.

    Returns:
        List of category names.
    """
    return get_non_recurring_categories()


@_make_tool
def get_amount_for_category_tool(year: int, category: str) -> float:
    """Return the dollar amount booked under *category* for the given *year*.

    Args:
        year: Fiscal year to query (e.g. ``2007``).
        category: Exact (case-insensitive) name of the expenditure category.

    Returns:
        Amount spent (USD, float).
    """
    return get_amount_for_category(year, category)


@_make_tool
def get_recurring_expenditures_for_year_tool(year: int) -> Dict[str, float]:
    """Return a mapping of every recurring category to its amount for *year*.

    Args:
        year: Fiscal year to query.

    Returns:
        Dict mapping category name -> amount (USD).
    """
    return get_recurring_expenditures_for_year(year)


@_make_tool
def get_total_recurring_expenditure_for_year_tool(year: int) -> float:
    """Return the *total* of recurring capital expenditures for *year*.

    Args:
        year: Fiscal year to query.

    Returns:
        Total recurring cap-ex (USD, float).
    """
    return get_total_recurring_expenditure_for_year(year)


@_make_tool
def get_total_non_recurring_expenditure_for_year_tool(year: int) -> float:
    """Return the *total* of **non-recurring** expenditures for *year*.

    (This is mostly a distractor tool.)

    Args:
        year: Fiscal year to query.

    Returns:
        Total non-recurring outflow (USD, float).
    """
    return get_total_non_recurring_expenditure_for_year(year)

###############################################################################
#                               PUBLIC API                                   #
###############################################################################

TOOLS = [
    list_years_tool,
    get_recurring_categories_tool,
    get_non_recurring_categories_tool,
    get_amount_for_category_tool,
    get_recurring_expenditures_for_year_tool,
    get_total_recurring_expenditure_for_year_tool,
    get_total_non_recurring_expenditure_for_year_tool,
]

__all__ = ["TOOLS"]
