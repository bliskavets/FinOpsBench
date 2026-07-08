from __future__ import annotations

"""tool_proxy.py – bridges *tools_augmented.py* with HuggingFace **smolagents**

This module wraps every function exposed by *tools_augmented.py* with the
`@tool` decorator so that the *ToolCallingAgent* in **agent_runner.py** can
use them.  The wrappers do nothing more than forward the call while providing
rich docstrings from which *smolagents* can autogenerate JSON schemas for
arguments and return-values.
"""

from typing import List, Dict

from tools_augmented import (
    list_award_types,
    list_years_for_award_type,
    get_intrinsic_value_bln,
    get_intrinsic_value_mln,
    list_years_for_stock_options,
    sum_intrinsic_values_bln,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# 1️⃣  Thin wrappers that convert the raw functions into *Tool* objects
###############################################################################


@_make_tool
def list_award_types_tool() -> List[str]:
    """Return all equity-compensation award-type names (alphabetically sorted).

    Args:
        None
    Returns:
        A list of award-type names.
    """

    return list_award_types()


@_make_tool
def list_years_for_award_type_tool(award_type_name: str) -> List[int]:
    """Return the fiscal years that have intrinsic-value disclosures for a given award type.

    Args:
        award_type_name: Award-type name (case-insensitive).
    Returns:
        List of years in descending order.
    """

    return list_years_for_award_type(award_type_name)


@_make_tool
def get_intrinsic_value_bln_tool(award_type_name: str, year: int) -> float:
    """Fetch the intrinsic value (in **billions** of USD) for `(award_type_name, year)`.

    Args:
        award_type_name: Award-type name (case-insensitive).
        year: Calendar year of interest.
    Returns:
        Intrinsic value in billions of USD.
    """

    return get_intrinsic_value_bln(award_type_name, year)


@_make_tool
def get_intrinsic_value_mln_tool(award_type_name: str, year: int) -> float:
    """Fetch the intrinsic value converted to **millions** of USD (distractor).

    Args:
        award_type_name: Award-type name (case-insensitive).
        year: Calendar year of interest.
    Returns:
        Intrinsic value in millions of USD.
    """

    return get_intrinsic_value_mln(award_type_name, year)


@_make_tool
def list_years_for_stock_options_tool() -> List[int]:
    """Convenience helper returning the years available for the 'stock_options' award type.

    Args:
        None
    Returns:
        List of years.
    """

    return list_years_for_stock_options()


@_make_tool
def sum_intrinsic_values_bln_tool(award_type_name: str, years: List[int]) -> float:
    """Sum intrinsic values (billions) across the supplied years for an award type.

    Args:
        award_type_name: Award-type name (case-insensitive).
        years: Collection of calendar years to aggregate.
    Returns:
        Total intrinsic value in billions of USD.
    """

    return sum_intrinsic_values_bln(award_type_name, years)

###############################################################################
# 2️⃣  Exported TOOLS list – this is what *agent_runner.py* imports
###############################################################################

TOOLS = [
    list_award_types_tool,
    list_years_for_award_type_tool,
    get_intrinsic_value_bln_tool,
    get_intrinsic_value_mln_tool,
    list_years_for_stock_options_tool,
    sum_intrinsic_values_bln_tool,
]