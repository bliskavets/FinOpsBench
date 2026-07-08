from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the domain-specific helpers located in ``tools_augmented.py``
as *smolagents* tools.  The Agent runner (`agent_runner.py`) simply imports the
``TOOLS`` list defined here and feeds it into `ToolCallingAgent`.

Each wrapper:
1. Merely forwards the call to its companion function in ``tools_augmented``.
2. Carries a complete, Google-style docstring so that *smolagents* can generate
   the JSON schema for the tool parameters automatically.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_expense_categories,
    list_available_years_for_category,
    get_quarterly_expenses,
    get_fiscal_year_expense_raw,
    sum_amounts,
    compute_percentage_increase,
    get_random_marketing_expense_sample,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return a sorted list of all available expense category names.

    Returns:
        List[str]: Category names present in the synthetic finance database.
    """

    return list_expense_categories()


@_make_tool
def list_available_years_for_category_tool(category_name: str) -> List[int]:
    """List calendar years that contain data for a given expense category.

    Args:
        category_name (str): Expense category name (e.g., ``"contingent_rent"``).

    Returns:
        List[int]: Sorted list of calendar years for which *any* record exists
        for the supplied category.
    """

    return list_available_years_for_category(category_name)


@_make_tool
def get_quarterly_expenses_tool(category_name: str, year: int) -> List[Tuple[str, float]]:
    """Fetch quarterly expense figures (Q1–Q4) for a category & year.

    Args:
        category_name (str): Name of the expense category.
        year (int): Calendar year of interest (e.g., ``2011``).

    Returns:
        List[Tuple[str, float]]: A list such as ``[("Q1", 0.4), ("Q2", 0.5), ...]``
        where amounts are expressed in *millions of USD*.
    """

    return get_quarterly_expenses(category_name, year)


@_make_tool
def get_fiscal_year_expense_raw_tool(category_name: str, year: int) -> float:
    """Return the stored full-year amount for the category & year.

    Note:
        For some categories (e.g., ``contingent_rent``) this pre-computed value
        may be intentionally inaccurate and should be verified by summing the
        quarterly figures.

    Args:
        category_name (str): Expense category name.
        year (int): Calendar year.

    Returns:
        float: Amount in millions of USD recorded for period ``'FY'``.
    """

    return get_fiscal_year_expense_raw(category_name, year)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Sum a list of numeric values with rounding.

    Args:
        amounts (List[float]): Values to be added together.

    Returns:
        float: Arithmetic sum of the supplied numbers (rounded to 4 decimal
        places to match the helper implementation).
    """

    return sum_amounts(amounts)


@_make_tool
def compute_percentage_increase_tool(old_value: float, new_value: float) -> str:
    """Compute and format the percentage increase from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): Value after the change.

    Returns:
        str: Percentage change, formatted either as an integer (e.g., ``"80%"``)
        or with two decimals (e.g., ``"12.34%"``).
    """

    return compute_percentage_increase(old_value, new_value)


@_make_tool
def get_random_marketing_expense_sample_tool(year: int) -> float:
    """Return a distracting marketing expense amount (irrelevant to main task).

    Args:
        year (int): Calendar year.

    Returns:
        float: Marketing expense in millions of USD for the supplied year.
    """

    return get_random_marketing_expense_sample(year)


###############################################################################
# Public list of tools expected by agent_runner.py                            #
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    list_available_years_for_category_tool,
    get_quarterly_expenses_tool,
    get_fiscal_year_expense_raw_tool,
    sum_amounts_tool,
    compute_percentage_increase_tool,
    get_random_marketing_expense_sample_tool,
]
