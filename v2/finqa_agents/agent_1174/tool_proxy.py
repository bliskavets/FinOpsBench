from __future__ import annotations

"""tool_proxy.py

Expose the helpers from ``tools_augmented.py`` as *smolagents*-compatible
functions.  Each wrapper is decorated with ``@_make_tool`` so that it can be
passed directly to a ``ToolCallingAgent``.

The *ONLY* purpose of this file is to create the ``TOOLS`` list that
``agent_runner.py`` imports.  No additional logic is implemented here.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_liability_categories,
    list_expense_categories,
    list_liability_years,
    get_liability_amount,
    get_expense_amount,
    compute_percentage_decrease,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_liability_categories_tool() -> List[str]:
    """Return every liability category stored in the synthetic finance DB.

    Args:
    Returns:
        List[str]: Alphabetically-sorted category names.
    """

    return list_liability_categories()


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return the category names for which *expense* figures exist.

    Primarily acts as a distractor – the optimal solution does **not** need
    this tool.

    Args:
    Returns:
        List[str]: Sorted list of category names containing expense data.
    """

    return list_expense_categories()


@_make_tool
def list_liability_years_tool(category_name: str) -> List[int]:
    """List fiscal years that contain liability data for a given category.

    Args:
        category_name: Human-readable category name, e.g.
            ``"Deferred Compensation and Benefit Liability"``.
    Returns:
        List[int]: Sorted list of years for which liability amounts exist.
    """

    return list_liability_years(category_name)


@_make_tool
def get_liability_amount_tool(category_name: str, year: int) -> float:
    """Fetch the *liability* amount (in millions of USD).

    Args:
        category_name: Name of the liability category to query.
        year: Fiscal year (e.g., ``2018``).
    Returns:
        float: Liability amount expressed in millions of USD.
    """

    return get_liability_amount(category_name, year)


@_make_tool
def get_expense_amount_tool(category_name: str, year: int) -> float:
    """Fetch the *expense* amount (in millions of USD).

    This is a distractor tool – it is **not** required in the shortest
    reasoning path.

    Args:
        category_name: Name of the expense category to query.
        year: Fiscal year.
    Returns:
        float: Expense amount expressed in millions of USD.
    """

    return get_expense_amount(category_name, year)


@_make_tool
def compute_percentage_decrease_tool(
    previous_value: float,
    current_value: float,
    decimals: int = 2,
) -> str:
    """Compute the percentage decrease from *previous_value* to *current_value*.

    Args:
        previous_value: Baseline numeric value (e.g., ``213.2``).
        current_value: Newer value to compare against the baseline (e.g.,
            ``196.2``).
        decimals: Number of decimal digits to include in the formatted result.
            Defaults to ``2``.
    Returns:
        str: Formatted percentage string, e.g. ``"7.97%"``.
    """

    return compute_percentage_decrease(previous_value, current_value, decimals)


###############################################################################
# Public list consumed by ``agent_runner.py``                                 #
###############################################################################

TOOLS = [
    list_liability_categories_tool,
    list_expense_categories_tool,
    list_liability_years_tool,
    get_liability_amount_tool,
    get_expense_amount_tool,
    compute_percentage_decrease_tool,
]
