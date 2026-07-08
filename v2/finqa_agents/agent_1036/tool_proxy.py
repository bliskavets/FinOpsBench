from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the same callable helpers that live in ``tools_augmented.py`` to
HuggingFace’s *smolagents* runtime.  Each helper is wrapped with the
``@_make_tool`` decorator so that *smolagents* can auto-generate the JSON
schemas required for function calling.

No new business logic is introduced here – every wrapper delegates straight
through to the underlying helper in ``tools_augmented``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

import tools_augmented  # Domain-specific helpers already on PYTHONPATH

###############################################################################
# Core tools (actually needed to solve the task)
###############################################################################


@_make_tool
def list_all_years_tool() -> List[int]:
    """Return a list of *all* fiscal years present in the database."""

    return tools_augmented.list_all_years()


@_make_tool
def find_latest_year_tool(years: List[int]) -> int:
    """Return the most recent (maximum) fiscal year contained in *years*.

    Args:
        years: List of integer calendar years (e.g., ``[2013, 2014, 2015]``).

    Returns:
        The latest year in the supplied list (e.g., ``2015``).
    """

    return tools_augmented.find_latest_year(years)


@_make_tool
def has_expense_tool(year: int, category_name: str) -> bool:
    """Check whether an expense entry exists for the given year & category.

    Args:
        year: Fiscal year (e.g., ``2015``).
        category_name: Expense category such as ``"legal expense"`` or
            ``"fdic expense"``.

    Returns:
        ``True`` if a corresponding row exists, otherwise ``False``.
    """

    return tools_augmented.has_expense(year, category_name)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar *year* into its surrogate key used by the DB.

    Args:
        year: Fiscal year (e.g., ``2015``).

    Returns:
        Integer surrogate key for the ``dim_year`` table.
    """

    return tools_augmented.get_year_id(year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate an expense *category* name into its surrogate key.

    Args:
        category_name: Case-insensitive category name (e.g., ``"fdic expense"``).

    Returns:
        Integer surrogate key for the ``dim_category`` table.
    """

    return tools_augmented.get_category_id(category_name)


@_make_tool
def get_expense_amount_by_ids_tool(year_id: int, category_id: int) -> float:
    """Return the expense amount (in USD *millions*) for the supplied IDs.

    Args:
        year_id: Surrogate key from ``dim_year``.
        category_id: Surrogate key from ``dim_category``.

    Returns:
        Expense amount expressed in millions of USD.
    """

    return tools_augmented.get_expense_amount_by_ids(year_id, category_id)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> str:
    """Return *part* as a percent of *whole*, rounded to one decimal place.

    Args:
        part: Numerator.
        whole: Denominator (must be non-zero).

    Returns:
        Percentage string suffixed with a percent sign (e.g., ``"41.3%"``).
    """

    return tools_augmented.calculate_percentage(part, whole)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_group_categories_tool(group_name: str) -> List[str]:
    """Return all category names that belong to the specified *group*.

    Args:
        group_name: Name of the category group (e.g., ``"noninterest"``).

    Returns:
        A list of category names that are members of the provided group.
    """

    return tools_augmented.get_group_categories(group_name)


@_make_tool
def get_marketing_expense_tool(year: int) -> float:
    """Return the *marketing expense* (USD millions) for the given fiscal year.

    Args:
        year: Fiscal year for which the marketing expense should be retrieved.

    Returns:
        Marketing expense expressed in millions of USD.
    """

    return tools_augmented.get_marketing_expense(year)

###############################################################################
# List of tools consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    # Core
    list_all_years_tool,
    find_latest_year_tool,
    has_expense_tool,
    get_year_id_tool,
    get_category_id_tool,
    get_expense_amount_by_ids_tool,
    calculate_percentage_tool,
    # Extras
    get_group_categories_tool,
    get_marketing_expense_tool,
]
