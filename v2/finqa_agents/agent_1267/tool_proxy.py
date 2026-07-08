from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented helper functions found in *tools_augmented.py* as
smolagents-compatible tools so that *agent_runner.py* can build and run a
ToolCallingAgent with them.

Each wrapper:
  • Imports the underlying helper from *tools_augmented.py*.
  • Is decorated with `@_make_tool` from *smolagents.tools`.
  • Provides a Google-style docstring (required by *smolagents*).

The list **TOOLS** is what *agent_runner.py* consumes.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_categories,
    list_obligation_types_by_category,
    get_obligation_amount,
    calculate_percentage,
    sample_random_obligation_type,
)

###############################################################################
#                           Tool wrappers                                     #
###############################################################################


@_make_tool
def list_categories_tool() -> List[str]:  # noqa: D401
    """Return every top-level obligation *category* stored in the DB.

    Args:
        None
    Returns:
        A list of category names sorted alphabetically.
    """

    return list_categories()


@_make_tool
def list_obligation_types_by_category_tool(category_name: str) -> List[str]:
    """Return obligation-type names that belong to *category_name*.

    Args:
        category_name: Exact name of the category whose obligation types you
            wish to list – e.g. "Contractual Obligations".
    Returns:
        Alphabetically-sorted list of obligation-type strings.
    """

    return list_obligation_types_by_category(category_name)


@_make_tool
def get_obligation_amount_tool(
    type_name: str,
    fiscal_year: int,
    bucket: str = "total",
) -> float:
    """Fetch the dollar amount (in millions) for a given obligation row.

    Args:
        type_name: Obligation type, e.g. "lease obligations".
        fiscal_year: Four-digit fiscal year, e.g. 2008.
        bucket: Time bucket such as "total", "less_than_1_year", etc.
    Returns:
        Amount in **millions of USD** corresponding to the requested row.
    """

    return get_obligation_amount(type_name, fiscal_year, bucket)


@_make_tool
def calculate_percentage_tool(
    numerator: float,
    denominator: float,
    rounded: bool = True,
) -> str:
    """Return *numerator / denominator* expressed as a percentage string.

    Args:
        numerator: The portion of interest.
        denominator: The whole against which the percentage is computed.
        rounded: If True (default) round to the nearest whole percent.
    Returns:
        Percentage string, e.g. "17%".
    """

    return calculate_percentage(numerator, denominator, rounded)


@_make_tool
def sample_random_obligation_type_tool() -> str:
    """Return the name of a random obligation type (mostly a distraction).

    Args:
        None
    Returns:
        A single obligation-type string chosen at random from the DB.
    """

    return sample_random_obligation_type()

###############################################################################
# Public registry                                                             #
###############################################################################

TOOLS = [
    list_categories_tool,
    list_obligation_types_by_category_tool,
    get_obligation_amount_tool,
    calculate_percentage_tool,
    sample_random_obligation_type_tool,
]
