from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin shim that exposes the helper functions defined in *tools_augmented.py*
through the @_make_tool decorator required by HuggingFace’s *smolagents*
package.  The agent_runner.py script imports the variable ``TOOLS`` from this
module in order to build the ToolCallingAgent.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers implemented in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_collateral_categories,
    get_primary_collateral_category,
    fetch_collateral_record,
    convert_to_billions,
    calculate_percent_change,
    get_random_financial_fact,
)

###############################################################################
# Wrappers – each exported as a smolagents-compatible *tool*
###############################################################################

@_make_tool
def list_all_collateral_categories_tool() -> List[str]:
    """Return every collateral category stored in the database.

    Returns:
        List[str]: A list containing the textual names of all collateral
        categories (order not guaranteed).
    """
    return list_all_collateral_categories()


@_make_tool
def get_primary_collateral_category_tool() -> str:
    """Return the collateral category flagged as the primary target.

    Returns:
        str: Name of the collateral category where *is_primary_target = 1*.
    """
    return get_primary_collateral_category()


@_make_tool
def fetch_collateral_record_tool(category_name: str, year: int) -> Tuple[float, str]:
    """Fetch the collateral amount and its unit for a given category/year.

    Args:
        category_name: Exact text name of the collateral category (case-sensitive).
        year: Calendar year to query (e.g., 2008).

    Returns:
        Tuple[float, str]: ``(amount, unit)`` where ``unit`` is "billion" or
        "million".
    """
    return fetch_collateral_record(category_name, year)


@_make_tool
def convert_to_billions_tool(amount: float, unit: str) -> float:
    """Convert *amount* expressed in *unit* to billions of USD.

    Args:
        amount: Numeric amount to convert.
        unit: Current unit – accepts "million" or "billion" (case-insensitive).

    Returns:
        float: Equivalent value expressed in **billions** of USD.
    """
    return convert_to_billions(amount, unit)


@_make_tool
def calculate_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value* (1-dp).

    Args:
        new_value: Later / reference value.
        old_value: Earlier / base value.

    Returns:
        float: Percentage change rounded to one decimal place.
    """
    return calculate_percent_change(new_value, old_value)


@_make_tool
def get_random_financial_fact_tool() -> str:
    """Return a random (likely irrelevant) financial fun fact.

    Returns:
        str: A financial trivia statement.
    """
    return get_random_financial_fact()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_collateral_categories_tool,
    get_primary_collateral_category_tool,
    fetch_collateral_record_tool,
    convert_to_billions_tool,
    calculate_percent_change_tool,
    get_random_financial_fact_tool,
]
