from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions contained in *tools_augmented.py*
as *smolagents*-compatible tools so that `agent_runner.py` can import a single
`TOOLS` list and wire them into a `ToolCallingAgent`.

Each wrapper is a very thin layer: it forwards the call to the underlying
function while providing a clear, explicit docstring – required by
*smolagents* so the LLM can see arguments / return-types in the OpenAPI
schema that gets generated under the hood.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_years,
    list_categories,
    get_category_id,
    get_expense_id,
    get_total_expense_amount,
    list_expense_components,
    get_component_amount,
    get_random_component,
)

###############################################################################
# Core tools – essential for solving the task
###############################################################################


@_make_tool
def list_years_tool() -> List[int]:
    """Return every fiscal year present in the synthetic finance database.

    Returns:
        List[int]: Sorted list of fiscal-year integers.
    """

    return list_years()


@_make_tool
def list_categories_tool() -> List[str]:
    """Return all distinct expense-category names (alphabetical order).

    Returns:
        List[str]: Category labels such as "amortization", "depreciation", etc.
    """

    return list_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Resolve an expense-category name to its primary-key identifier.

    Args:
        category_name (str): Case-insensitive category name.
    Returns:
        int: The corresponding *expense_categories.id* value.
    """

    return get_category_id(category_name)


@_make_tool
def get_expense_id_tool(year: int, category_name: str) -> int:
    """Return the *expenses.id* row for a given (year, category) pair.

    Args:
        year (int): Fiscal year, e.g. 2013.
        category_name (str): Category label, e.g. "amortization".
    Returns:
        int: Primary-key id from *expenses* table.
    """

    return get_expense_id(year, category_name)


@_make_tool
def get_total_expense_amount_tool(expense_id: int) -> float:
    """Fetch the total amount (USD millions) recorded for an expense row.

    Args:
        expense_id (int): Identifier from ``get_expense_id_tool``.
    Returns:
        float: Total amount in *millions* of USD.
    """

    return get_total_expense_amount(expense_id)


@_make_tool
def list_expense_components_tool(expense_id: int) -> List[Tuple[int, str, float]]:
    """List breakdown components for a specified expense.

    Args:
        expense_id (int): Identifier from ``get_expense_id_tool``.
    Returns:
        List[Tuple[int, str, float]]: (component_id, name, amount_million).
    """

    return list_expense_components(expense_id)


@_make_tool
def get_component_amount_tool(expense_id: int, keyword: str) -> float:
    """Return the amount for the first component whose description contains *keyword*.

    Args:
        expense_id (int): Identifier from ``get_expense_id_tool``.
        keyword (str): Case-insensitive substring such as "term c-2".
    Returns:
        float: Component amount in millions of USD.
    """

    return get_component_amount(expense_id, keyword)


###############################################################################
# Supplementary / exploration helper (not required but harmless)
###############################################################################


@_make_tool
def get_random_component_tool(year: int, category_name: str) -> Tuple[str, float]:
    """Return a random component (name, amount) for exploratory purposes.

    Args:
        year (int): Fiscal year.
        category_name (str): Category label.
    Returns:
        Tuple[str, float]: *(component_name, amount_million)* pair.
    """

    return get_random_component(year, category_name)


###############################################################################
# Public registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_years_tool,
    list_categories_tool,
    get_category_id_tool,
    get_expense_id_tool,
    get_total_expense_amount_tool,
    list_expense_components_tool,
    get_component_amount_tool,
    get_random_component_tool,
]
