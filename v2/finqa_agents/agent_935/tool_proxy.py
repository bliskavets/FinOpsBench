from __future__ import annotations

"""tool_proxy.py

Expose the business-oriented helper functions from *tools_augmented.py* as
smolagents compatible **tools**.  Each wrapper adds a docstring that conforms
to the expectation of `smolagents.tools.tool`, namely that every *parameter*
mentioned in the function signature is documented under an "Args:" section.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_fiscal_years,
    list_cash_flow_classifications,
    list_categories_for_year,
    search_categories,
    get_cash_flow_amount,
    sum_cash_flows,
)

###############################################################################
# Thin wrappers – turn plain Python functions into smolagents Tool objects 🧩
###############################################################################


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return the list of fiscal years for which any cash-flow data exists.

    Args:
    Returns:
        Sorted list of fiscal years present in the database (e.g. ``[2017, 2018, 2019]``).
    """

    return list_available_fiscal_years()


@_make_tool
def list_cash_flow_classifications_tool() -> List[str]:
    """Return the distinct top-level cash-flow classifications.

    Examples include ``"operating"``, ``"investing"``, ``"financing"`` and
    ``"other"``.

    Args:
    Returns:
        List of unique classification names sorted alphabetically.
    """

    return list_cash_flow_classifications()


@_make_tool
def list_categories_for_year_tool(
    fiscal_year: int,
    classification: Optional[str] = None,
) -> List[str]:
    """List cash-flow category names that have data for *fiscal_year*.

    Args:
        fiscal_year: Target fiscal year (e.g., ``2019``).
        classification: Optional classification filter (case-insensitive). Typical
            values are ``"operating"``, ``"investing"``, ``"financing"`` or
            ``"other"``.  If *None*, no classification filtering is applied.

    Returns:
        A list of category names that satisfy the requested criteria.
    """

    return list_categories_for_year(fiscal_year, classification=classification)


@_make_tool
def search_categories_tool(keyword: str) -> List[str]:
    """Fuzzy search category names that **contain** *keyword*.

    Args:
        keyword: Sub-string to look for inside category names (case-insensitive).

    Returns:
        Alphabetically sorted list of matching category names.
    """

    return search_categories(keyword)


@_make_tool
def get_cash_flow_amount_tool(category_name: str, fiscal_year: int) -> float:
    """Return the signed cash-flow amount (in millions) for a single category.

    Args:
        category_name: Exact cash-flow category name (must match a database row).
        fiscal_year: Fiscal year to query (e.g., ``2019``).

    Returns:
        Cash-flow amount in **millions** of the reporting currency. Positive
        values indicate a source of cash; negative values indicate a use of
        cash.
    """

    return get_cash_flow_amount(category_name, fiscal_year)


@_make_tool
def sum_cash_flows_tool(category_names: List[str], fiscal_year: int) -> float:
    """Return the rounded sum of several cash-flow categories for one year.

    Args:
        category_names: Collection of category names to aggregate.
        fiscal_year: Fiscal year whose figures should be summed.

    Returns:
        Aggregate cash-flow amount (in millions) rounded to one decimal place.
    """

    return sum_cash_flows(category_names, fiscal_year)


###############################################################################
# Public list imported by agent_runner.py
###############################################################################

TOOLS = [
    list_available_fiscal_years_tool,
    list_cash_flow_classifications_tool,
    list_categories_for_year_tool,
    search_categories_tool,
    get_cash_flow_amount_tool,
    sum_cash_flows_tool,
]
