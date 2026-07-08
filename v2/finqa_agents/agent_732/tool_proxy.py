from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *augmented* finance-domain helper functions as **smolagents** tools
so that `agent_runner.py` (provided externally) can import and use them.

The concrete business logic already lives in *tools_augmented.py* – this file
only wraps those callables with the `@tool` decorator from *smolagents* and
collects them in the TOOLS list expected by the runner.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_categories,
    get_category_components,
    get_component_year_end_balance,
    get_total_balance_for_category,
    list_years_with_financial_data,
    get_marketing_reserve_balance,
    get_company_wide_liabilities,
)

###############################################################################
#                             WRAPPED TOOL DEFINITIONS                       #
###############################################################################


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return all balance-category names present in the synthetic database.

    Returns:
        List[str]: Alphabetically sorted category names.
    """

    return list_available_categories()


@_make_tool
def get_category_components_tool(category_name: str) -> List[str]:
    """Return every component belonging to *category_name*.

    Args:
        category_name: Name of the balance category, e.g. "litigation_settlements".

    Returns:
        List[str]: Component names ordered by their identifier.
    """

    return get_category_components(category_name)


@_make_tool
def get_component_year_end_balance_tool(component_name: str, year: int) -> int:
    """Return the year-end balance for a single component.

    Args:
        component_name: Component whose balance is required.
        year: Calendar year of interest (e.g. 2007).

    Returns:
        int: Balance expressed in *millions* of USD.
    """

    return get_component_year_end_balance(component_name, year)


@_make_tool
def get_total_balance_for_category_tool(category_name: str, year: int) -> int:
    """Return the aggregated year-end balance for an entire category.

    Args:
        category_name: Name of the balance category.
        year: Calendar year of interest.

    Returns:
        int: Total balance (millions of USD).
    """

    return get_total_balance_for_category(category_name, year)


@_make_tool
def list_years_with_financial_data_tool() -> List[int]:
    """Return the list of calendar years for which data exist.

    Returns:
        List[int]: Sorted years present in the dataset.
    """

    return list_years_with_financial_data()


# ---------------------  Non-essential / distractor tools  --------------------


@_make_tool
def get_marketing_reserve_balance_tool(year: int) -> int:
    """Return the *marketing_reserve* balance (distractor helper).

    Args:
        year: Calendar year whose marketing-reserve balance is requested.

    Returns:
        int: Balance in millions of USD.
    """

    return get_marketing_reserve_balance(year)


@_make_tool
def get_company_wide_liabilities_tool(year: int) -> int:
    """Return the grand total of all components across every category.

    Args:
        year: Calendar year of interest.

    Returns:
        int: Company-wide liabilities (millions of USD).
    """

    return get_company_wide_liabilities(year)


###############################################################################
#                         TOOL REGISTRY REQUIRED BY RUNNER                    #
###############################################################################

TOOLS = [
    list_available_categories_tool,
    get_category_components_tool,
    get_component_year_end_balance_tool,
    get_total_balance_for_category_tool,
    list_years_with_financial_data_tool,
    get_marketing_reserve_balance_tool,
    get_company_wide_liabilities_tool,
]
