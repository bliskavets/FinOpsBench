from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers from ``tools_augmented.py`` to the
*smolagents* framework.  Each helper is wrapped with the
``@smolagents.tools.tool`` decorator so that the library can build a JSON
schema for parameter validation and automatic tool invocation during a chat.

The resulting ``TOOLS`` list is imported by *agent_runner.py* and fed into
``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_components_by_category,
    get_year_end_balance,
    absolute_amount,
    ratio,
    ratio_to_percentage,
    random_finance_fact,
)

###############################################################################
#                               WRAPPER TOOLS                                #
###############################################################################


@_make_tool
def list_components_by_category_tool(category: str) -> List[str]:
    """Return the names of OCI components that belong to *category*.

    Args:
        category: Component category (case-insensitive), e.g. ``"currency"``.

    Returns:
        Alphabetically-sorted list of component names.
    """

    return list_components_by_category(category)


@_make_tool
def get_year_end_balance_tool(component_name: str, fiscal_year: int) -> float:
    """Fetch the pre-tax OCI balance for *component_name* at year-end *fiscal_year*.

    Args:
        component_name: Exact name of the OCI component stored in the DB.
        fiscal_year:    Calendar year (e.g. ``2007``).

    Returns:
        Balance in **millions of USD**.
    """

    return get_year_end_balance(component_name, fiscal_year)


@_make_tool
def absolute_amount_tool(value: float) -> float:
    """Return the absolute (non-negative) magnitude of *value*.

    Args:
        value: Numeric value (positive or negative).

    Returns:
        ``abs(value)``.
    """

    return absolute_amount(value)


@_make_tool
def ratio_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator*.

    Args:
        numerator:   Numerator of the ratio.
        denominator: Denominator (must not be zero).

    Returns:
        The resulting ratio.
    """

    return ratio(numerator, denominator)


@_make_tool
def ratio_to_percentage_tool(r: float) -> float:
    """Convert a ratio (e.g. ``0.123``) to a percentage (``12.3``).

    Args:
        r: Ratio to convert.

    Returns:
        Percentage value.
    """

    return ratio_to_percentage(r)


@_make_tool
def random_finance_fact_tool() -> str:
    """Return a random finance-related fact (primarily a distractor)."""

    return random_finance_fact()


###############################################################################
#                            PUBLIC TOOL REGISTRY                             #
###############################################################################

TOOLS = [
    list_components_by_category_tool,
    get_year_end_balance_tool,
    absolute_amount_tool,
    ratio_tool,
    ratio_to_percentage_tool,
    random_finance_fact_tool,
]
