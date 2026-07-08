from __future__ import annotations

"""Tool proxy exposing the augmented finance helpers to **smolagents**.

This file is imported by *agent_runner.py*.  It wraps the low-level helper
functions found in `tools_augmented.py` with the `@tool` decorator supplied by
`smolagents`, then exports them in a list called ``TOOLS``.
"""

from typing import List

# ---------------------------------------------------------------------------
# Third-party – smolagents                                                    
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the test runner provides it
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain helpers – the real business logic lives here                         
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_expense_categories,
    get_yearly_total_for_expense_category,
    get_yearly_total_tax_benefit_for_category,
    get_monthly_breakdown,
    calculate_effective_tax_rate,
)

###############################################################################
#                          Tool-wrapper functions                             #
###############################################################################


@_make_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return the names of **all** expense categories tracked in the system.

    Args:
        None

    Returns:
        A list of expense-category names (strings) sorted alphabetically.
    """

    return list_all_expense_categories()


@_make_tool
def get_yearly_total_for_expense_category_tool(year: int, category_name: str) -> int:
    """Return the **total amount** booked to *category_name* for *year*.

    Args:
        year: Fiscal year (e.g., ``2016``).
        category_name: Exact name of the expense category (case-sensitive).

    Returns:
        The sum of the twelve monthly expense amounts for that category and
        fiscal year, expressed in whole US dollars.
    """

    return get_yearly_total_for_expense_category(year, category_name)


@_make_tool
def get_yearly_total_tax_benefit_for_category_tool(year: int, category_name: str) -> int:
    """Return the annual **tax benefit** associated with an expense category.

    Args:
        year: Fiscal year of interest (e.g., ``2016``).
        category_name: Name of the expense category whose tax benefit should
            be retrieved.

    Returns:
        Total tax benefit for the specified category and year, in whole US
        dollars.
    """

    return get_yearly_total_tax_benefit_for_category(year, category_name)


@_make_tool
def get_monthly_breakdown_tool(year: int, category_name: str) -> List[int]:
    """Return the 12-month breakdown of an expense category.

    Args:
        year: Fiscal year (e.g., ``2016``).
        category_name: Name of the expense category.

    Returns:
        A list of 12 integers where each element corresponds to the amount
        booked in that month (month 1 = January, …, month 12 = December).
    """

    return get_monthly_breakdown(year, category_name)


@_make_tool
def calculate_effective_tax_rate_tool(expense: int, tax_benefit: int) -> float:
    """Compute the effective tax rate applied to a given expense.

    Args:
        expense: Expense amount in whole US dollars (denominator).
        tax_benefit: Tax-benefit amount in whole US dollars (numerator).

    Returns:
        The effective tax rate expressed as a percentage, rounded to one
        decimal place (e.g., ``32.1`` corresponds to 32.1 %).
    """

    return calculate_effective_tax_rate(expense, tax_benefit)

###############################################################################
#                       List of tools exposed to the agent                    #
###############################################################################

TOOLS = [
    list_all_expense_categories_tool,
    get_yearly_total_for_expense_category_tool,
    get_yearly_total_tax_benefit_for_category_tool,
    get_monthly_breakdown_tool,
    calculate_effective_tax_rate_tool,
]
