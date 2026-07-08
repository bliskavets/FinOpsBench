from __future__ import annotations

"""tool_proxy.py

Thin wrappers that expose the public callables from ``tools_augmented.py`` to
HuggingFace's *smolagents* library.  Every wrapper is decorated with
``@_make_tool`` so that the agent runner can pass them to a
``ToolCallingAgent``.  The docstrings follow the Google-style *Args*/ *Returns*
convention required by *smolagents*' JSON-schema generator.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_expense_categories,
    list_expense_types,
    get_category_id,
    get_type_id,
    get_years_for_category_type,
    get_expense_amount_million,
    convert_million_to_dollars,
    calculate_percentage_change,
)

################################################################################
# Wrapper definitions – one for every public tool in *tools_augmented.py*
################################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return all available *expense category* names.

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_expense_categories()


@_make_tool
def list_expense_types_tool() -> List[str]:
    """Return all available *expense type* names (e.g. ``SG&A``).

    Returns:
        A list of expense-type names sorted alphabetically.
    """
    return list_expense_types()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a human-readable *category* name to its surrogate key.

    Args:
        category_name: The exact category name, such as ``"Rent Expense"``.

    Returns:
        Integer primary-key representing the category inside the database.
    """
    return get_category_id(category_name)


@_make_tool
def get_type_id_tool(type_name: str) -> int:
    """Translate a human-readable *expense-type* name to its surrogate key.

    Args:
        type_name: Expense-type name, e.g. ``"SG&A"``.

    Returns:
        Integer primary-key representing the expense type inside the database.
    """
    return get_type_id(type_name)


@_make_tool
def get_years_for_category_type_tool(category_id: int, type_id: int) -> List[int]:
    """List fiscal years that exist for a given *(category, type)* combination.

    Args:
        category_id: Surrogate key obtained from ``get_category_id_tool``.
        type_id: Surrogate key obtained from ``get_type_id_tool``.

    Returns:
        Sorted list of fiscal years, e.g. ``[2012, 2013, 2014]``.
    """
    return get_years_for_category_type(category_id, type_id)


@_make_tool
def get_expense_amount_million_tool(category_id: int, type_id: int, year: int) -> float:
    """Fetch the expense amount (in millions USD) for the specified tuple.

    Args:
        category_id: Surrogate key for the expense category.
        type_id: Surrogate key for the expense type.
        year: Four-digit fiscal year.

    Returns:
        Monetary amount expressed in *millions* of USD (e.g., ``59.0``).
    """
    return get_expense_amount_million(category_id, type_id, year)


@_make_tool
def convert_million_to_dollars_tool(amount_million: float) -> float:
    """Convert a figure expressed in millions of USD to raw USD.

    Args:
        amount_million: Monetary amount in millions (e.g., ``59.0``).

    Returns:
        Equivalent amount in raw dollars (e.g., ``59000000.0``).
    """
    return convert_million_to_dollars(amount_million)


@_make_tool
def calculate_percentage_change_tool(original: float, new: float, decimals: int = 0) -> str:
    """Compute the percentage change from *original* to *new*.

    Args:
        original: Baseline value.
        new: New value to compare against the baseline.
        decimals: Number of decimal places to include (default: ``0``).

    Returns:
        Percentage change formatted with a trailing percent sign, e.g. ``"41%"``.
    """
    return calculate_percentage_change(original, new, decimals)

################################################################################
# Public symbol that agent_runner.py expects
################################################################################

TOOLS = [
    list_expense_categories_tool,
    list_expense_types_tool,
    get_category_id_tool,
    get_type_id_tool,
    get_years_for_category_type_tool,
    get_expense_amount_million_tool,
    convert_million_to_dollars_tool,
    calculate_percentage_change_tool,
]
