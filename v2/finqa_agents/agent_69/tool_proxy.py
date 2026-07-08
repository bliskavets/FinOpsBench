from __future__ import annotations

"""tool_proxy.py
-----------------
Defines the list of *smolagents* tool objects (`TOOLS`) that the runner
script (`agent_runner.py`) imports.  Each tool is a thin wrapper around the
corresponding domain-specific function found in `tools_augmented.py` and is
registered with the `@tool` decorator so that *smolagents* can auto-generate
the JSON schema needed for function-calling LLMs.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_intangible_asset_categories,
    get_amortisable_intangible_categories,
    is_category_amortisable,
    get_accumulated_amortisation_thousand,
    get_annual_amortisation_expense,
    convert_thousand_to_million,
    sum_numbers,
    goodwill_impairment_status,
    get_non_amortisable_categories,
)

###############################################################################
#                               CORE TOOLS                                   #
###############################################################################


@_make_tool
def list_intangible_asset_categories_tool() -> List[str]:
    """Return every recorded intangible-asset category name in the database."""

    return list_intangible_asset_categories()


@_make_tool
def get_amortisable_intangible_categories_tool() -> List[str]:
    """Return the subset of intangible-asset categories that are amortisable."""

    return get_amortisable_intangible_categories()


@_make_tool
def is_category_amortisable_tool(category: str) -> bool:
    """Determine whether a single category is amortisable.

    Args:
        category: Exact category name returned by
          `list_intangible_asset_categories_tool()`.

    Returns:
        True if the category is amortisable, otherwise False.
    """

    return is_category_amortisable(category)


@_make_tool
def get_accumulated_amortisation_thousand_tool(category: str, year: int) -> float:
    """Fetch accumulated amortisation for *one* category and year (thousands USD).

    Args:
        category: Intangible-asset category name.
        year: Fiscal year-end (e.g., 2005).

    Returns:
        Accumulated amortisation expressed in *thousands* of USD.
    """

    return get_accumulated_amortisation_thousand(category, year)


@_make_tool
def get_annual_amortisation_expense_tool(category: str, year: int) -> float:
    """Return the amortisation expense for a category and year (millions USD).

    Args:
        category: Intangible-asset category name.
        year: Fiscal year (e.g., 2006).

    Returns:
        Amortisation expense in *millions* of USD.
    """

    return get_annual_amortisation_expense(category, year)


@_make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert an amount expressed in thousands of dollars to millions.

    Args:
        amount_thousand: Monetary value in thousands of USD.

    Returns:
        Equivalent value in millions of USD.
    """

    return convert_thousand_to_million(amount_thousand)


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        numbers: A list of numeric values.

    Returns:
        The sum of the supplied numbers.
    """

    return sum_numbers(numbers)

###############################################################################
#                         SUPPLEMENTARY / NOISE TOOLS                        #
###############################################################################


@_make_tool
def goodwill_impairment_status_tool() -> str:
    """Return the company’s goodwill-impairment disclosure (irrelevant to task)."""

    return goodwill_impairment_status()


@_make_tool
def get_non_amortisable_categories_tool() -> List[str]:
    """Return intangible-asset categories that are *not* amortisable."""

    return get_non_amortisable_categories()


# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_intangible_asset_categories_tool,
    get_amortisable_intangible_categories_tool,
    is_category_amortisable_tool,
    get_accumulated_amortisation_thousand_tool,
    get_annual_amortisation_expense_tool,
    convert_thousand_to_million_tool,
    sum_numbers_tool,
    goodwill_impairment_status_tool,
    get_non_amortisable_categories_tool,
]
