from __future__ import annotations

"""tool_proxy.py

This file exposes the domain-specific helper functions contained in
`tools_augmented.py` as *smolagents* compatible tools.  Each function is
wrapped with the `@_make_tool` decorator which automatically generates the
JSON schema required for structured function-calling.

The list `TOOLS` is the single source imported by `agent_runner.py` to wire
these tools into the LLM agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_entities_by_category,
    get_price,
    get_dividend,
    list_index_components,
    calculate_percentage_decrease,
    absolute_difference,
    format_percentage,
)

# ---------------------------------------------------------------------------
# Thin wrappers – one per helper function
# ---------------------------------------------------------------------------


@_make_tool
def list_entities_by_category_tool(category: str) -> List[str]:
    """Return the names of all entities that belong to *category*.

    Args:
        category (str): Category to filter for (e.g., "index", "company").

    Returns:
        List[str]: Sorted list of entity names that fall under the category.
    """

    return list_entities_by_category(category)


@_make_tool
def get_price_tool(entity_name: str, year: int) -> float:
    """Get the end-of-year value (USD) for *entity_name* at *year*.

    Args:
        entity_name (str): Entity whose price/value is requested.
        year (int): Four-digit calendar year (e.g., 2017).

    Returns:
        float: Recorded price/value in USD.
    """

    return get_price(entity_name, year)


@_make_tool  # distractor
def get_dividend_tool(entity_name: str, year: int) -> float:
    """Return the dividend paid by *entity_name* during *year* (distractor).

    Args:
        entity_name (str): Company or index.
        year (int): Fiscal year of interest.

    Returns:
        float: Dividend amount in USD.
    """

    return get_dividend(entity_name, year)


@_make_tool  # distractor
def list_index_components_tool(index_name: str) -> List[str]:
    """List the constituent companies that make up *index_name*.

    Args:
        index_name (str): Name of the equity index.

    Returns:
        List[str]: Names of component companies.
    """

    return list_index_components(index_name)


@_make_tool
def calculate_percentage_decrease_tool(initial_value: float, final_value: float) -> float:
    """Compute the percentage decrease from *initial_value* to *final_value*.

    Formula: ((initial − final) / initial) × 100

    Args:
        initial_value (float): Starting value.
        final_value (float): Ending value.

    Returns:
        float: Percentage decrease (positive number).
    """

    return calculate_percentage_decrease(initial_value, final_value)


@_make_tool
def absolute_difference_tool(val1: float, val2: float) -> float:
    """Return the absolute numerical difference |val1 − val2|.

    Args:
        val1 (float): First numeric value.
        val2 (float): Second numeric value.

    Returns:
        float: Absolute difference between the two values.
    """

    return absolute_difference(val1, val2)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with specified precision.

    Args:
        value (float): Numeric value to format.
        decimals (int, optional): Number of decimal places. Defaults to 1.

    Returns:
        str: Formatted percentage string, e.g., "2.3%".
    """

    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Master list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_entities_by_category_tool,
    get_price_tool,
    get_dividend_tool,
    list_index_components_tool,
    calculate_percentage_decrease_tool,
    absolute_difference_tool,
    format_percentage_tool,
]
