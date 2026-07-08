from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around the helper
functions defined in tools_augmented.py.

The *agent_runner.py* script expects to import a list called **TOOLS** that
contains *smolagents* tool objects.  Each wrapper below is a very thin façade
around the real business-logic function; the only purpose of these wrappers is
to expose JSON-schema metadata through the `@smolagents.tools.tool` decorator
so that the LLM can discover and invoke them at runtime.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    calculate_percentage,
    find_acquisitions_by_country,
    get_amount_for_category,
    list_all_acquisitions,
    list_categories_by_classification,
    list_categories_for_acquisition,
    sum_liabilities,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_make_tool
def list_all_acquisitions_tool() -> List[str]:
    """Return the names of every acquisition stored in the synthetic database."""

    return list_all_acquisitions()


@_make_tool
def find_acquisitions_by_country_tool(country: str) -> List[str]:
    """Return acquisition names whose *country* field matches the supplied value.

    Args:
        country: Country name (case-insensitive), e.g. "Russia".
    Returns:
        A list of acquisition names located in the given country.
    """

    return find_acquisitions_by_country(country)


@_make_tool
def list_categories_for_acquisition_tool(acquisition_name: str) -> List[str]:
    """List all purchase-price-allocation categories for *acquisition_name*.

    Args:
        acquisition_name: Exact acquisition name as stored in the DB.
    Returns:
        A list of category names associated with the acquisition.
    """

    return list_categories_for_acquisition(acquisition_name)


@_make_tool
def get_amount_for_category_tool(acquisition_name: str, category_name: str) -> int:  # noqa: D401,E501
    """Retrieve the amount (in thousands of USD) for the specified category.

    Args:
        acquisition_name: The acquisition whose PPA data we are querying.
        category_name: Category to fetch (case-insensitive).
    Returns:
        Integer amount; liabilities are negative.
    """

    return get_amount_for_category(acquisition_name, category_name)


@_make_tool
def calculate_percentage_tool(
    numerator: int,
    denominator: int,
    rounding: str = "nearest_int",
) -> str:
    """Express *numerator* as a percentage of *denominator*.

    Args:
        numerator: Numerator value.
        denominator: Denominator value (must be non-zero).
        rounding: Rounding policy – currently only "nearest_int" supported.
    Returns:
        Percentage formatted as a string, e.g. "36%".
    """

    return calculate_percentage(numerator, denominator, rounding)


@_make_tool
def sum_liabilities_tool(acquisition_name: str) -> int:
    """Return the aggregate amount of all liability line-items for the acquisition.

    Args:
        acquisition_name: Name of the acquisition.
    Returns:
        Sum of liability amounts (negative integer).
    """

    return sum_liabilities(acquisition_name)


@_make_tool
def list_categories_by_classification_tool(classification: str) -> List[str]:
    """Return category names that belong to the specified *classification*.

    Args:
        classification: Either "asset" or "liability" (case-insensitive).
    Returns:
        List of matching category names.
    """

    return list_categories_by_classification(classification)


###############################################################################
#                         AGENT-RUNNER VISIBLE EXPORTS                         #
###############################################################################

TOOLS = [
    list_all_acquisitions_tool,
    find_acquisitions_by_country_tool,
    list_categories_for_acquisition_tool,
    get_amount_for_category_tool,
    calculate_percentage_tool,
    sum_liabilities_tool,
    list_categories_by_classification_tool,
]
