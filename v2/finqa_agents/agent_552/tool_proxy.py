from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* to a HuggingFace
*smolagents* ToolCallingAgent.

Each helper is wrapped with the @_make_tool decorator so that smolagents can
create the JSON-schema needed for function-calling LLMs.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_institutions,
    list_child_categories,
    get_loan_amount,
    sum_amounts,
    compute_percentage,
    average_amount_across_institutions,
    total_for_category_over_years,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def list_institutions_tool() -> List[str]:
    """Return a sorted list of the financial institutions in the database.

    Args:
        None

    Returns:
        A list of institution names.
    """

    return list_institutions()


@_make_tool
def list_child_categories_tool(parent_category_name: str) -> List[str]:
    """Return direct child categories of the supplied parent loan category.

    Args:
        parent_category_name: The *exact* (case-insensitive) name of the parent
            loan category whose immediate children you want to retrieve.

    Returns:
        A list with the names of the direct child loan categories.
    """

    return list_child_categories(parent_category_name)


@_make_tool
def get_loan_amount_tool(
    institution_name: str, category_name: str, year: int
) -> float:
    """Retrieve the booked amount for an institution / category / year.

    Args:
        institution_name: Legal name of the institution (case-insensitive).
        category_name:    Loan category whose balance you want.
        year:             Fiscal year (e.g., 2016).

    Returns:
        The amount (in USD *millions*).
    """

    return get_loan_amount(institution_name, category_name, year)


@_make_tool
def sum_amounts_tool(
    institution_name: str, category_names: List[str], year: int
) -> float:
    """Sum several loan category amounts for an institution and fiscal year.

    Args:
        institution_name: Institution to query.
        category_names:   List of loan categories to aggregate.
        year:             Fiscal year.

    Returns:
        Aggregate amount in USD millions.
    """

    return sum_amounts(institution_name, category_names, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, rounding: str = "round") -> float:
    """Compute (part ÷ whole) × 100.

    Args:
        part:     Numerator of the ratio.
        whole:    Denominator of the ratio.
        rounding: If "round" (default) the result is rounded to the nearest
                   integer; otherwise the raw float is returned.

    Returns:
        The percentage value.
    """

    return compute_percentage(part, whole, rounding)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def average_amount_across_institutions_tool(category_name: str, year: int) -> float:
    """Return the mean amount across *all* institutions for a category/year.

    Args:
        category_name: Loan category.
        year:          Fiscal year.

    Returns:
        Average amount (USD millions).
    """

    return average_amount_across_institutions(category_name, year)


@_make_tool
def total_for_category_over_years_tool(institution_name: str, category_name: str) -> float:
    """Sum a category across all fiscal years for a given institution.

    Args:
        institution_name: Institution to query.
        category_name:    Loan category.

    Returns:
        Total amount (USD millions) across all years.
    """

    return total_for_category_over_years(institution_name, category_name)

###############################################################################
# List of tools that agent_runner.py will import                              #
###############################################################################

TOOLS = [
    list_institutions_tool,
    list_child_categories_tool,
    get_loan_amount_tool,
    sum_amounts_tool,
    compute_percentage_tool,
    average_amount_across_institutions_tool,
    total_for_category_over_years_tool,
]
