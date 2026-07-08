from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in *tools_augmented.py* as
smolagents-compatible tools so that they can be consumed by *agent_runner.py*.

Every underlying function is wrapped with the ``@tool`` decorator (imported
here as ``_make_tool``) and all wrappers are collected in the public ``TOOLS``
list that *agent_runner.py* expects to import.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_contractual_obligation_categories,
    list_relevant_contractual_obligation_categories,
    is_category_relevant,
    list_payment_periods,
    get_period_code_by_description,
    get_payment_amount_for_category_and_period,
    sum_payments_across_categories,
)

###############################################################################
# Wrapper functions (smolagents tools)                                        #
###############################################################################


@_make_tool
def list_all_contractual_obligation_categories_tool() -> List[str]:
    """Return every contractual-obligation category present in the database.

    Noise (irrelevant) categories are included; callers must filter them out
    if they only need the official disclosure rows.

    Returns:
        A list of *all* category names, relevant and irrelevant alike.
    """

    return list_all_contractual_obligation_categories()


@_make_tool
def list_relevant_contractual_obligation_categories_tool() -> List[str]:
    """Return only the categories that are officially part of the disclosure.

    Returns:
        A list of category names that are flagged as *relevant*.
    """

    return list_relevant_contractual_obligation_categories()


@_make_tool
def is_category_relevant_tool(category_name: str) -> bool:
    """Tell whether *category_name* belongs to the official disclosure.

    Args:
        category_name: Exact contractual-obligation category name.

    Returns:
        ``True`` if the category is relevant, ``False`` otherwise.
    """

    return is_category_relevant(category_name)


@_make_tool
def list_payment_periods_tool():
    """List all payment-period codes together with their human descriptions.

    Returns:
        A list of tuples ``(code, description)`` ordered by canonical sort
        order.
    """

    return list_payment_periods()


@_make_tool
def get_period_code_by_description_tool(description: str) -> Optional[str]:
    """Translate a human-readable period description into its compact code.

    Args:
        description: The exact period description as stored in the database
            (e.g., "Payments due in less than 1 year").

    Returns:
        The corresponding period code (e.g., "LT1Y") or ``None`` if the
        description cannot be resolved.
    """

    return get_period_code_by_description(description)


@_make_tool
def get_payment_amount_for_category_and_period_tool(
    category_name: str, period_description: str
) -> Optional[int]:
    """Return the monetary amount (in millions USD) for a given pair.

    Args:
        category_name: Contractual-obligation category.
        period_description: Human-readable payment-period description.

    Returns:
        Amount in millions, or ``None`` if the (category, period) tuple is
        absent from the database.
    """

    return get_payment_amount_for_category_and_period(category_name, period_description)


@_make_tool
def sum_payments_across_categories_tool(
    category_names: List[str], period_description: str
) -> Optional[int]:
    """Sum payment amounts for *category_names* over *period_description*.

    Args:
        category_names: List of contractual-obligation category names.
        period_description: Human-readable payment-period description.

    Returns:
        The total amount (in millions USD) or ``None`` if the period
        description is invalid.
    """

    return sum_payments_across_categories(category_names, period_description)

###############################################################################
# Public list of tools (imported by agent_runner.py)                          #
###############################################################################

TOOLS = [
    list_all_contractual_obligation_categories_tool,
    list_relevant_contractual_obligation_categories_tool,
    is_category_relevant_tool,
    list_payment_periods_tool,
    get_period_code_by_description_tool,
    get_payment_amount_for_category_and_period_tool,
    sum_payments_across_categories_tool,
]
