from __future__ import annotations

"""tool_proxy.py – Bridge module that makes the helper functions residing in
*tools_augmented.py* available to a *smolagents* ToolCallingAgent.

Each helper is wrapped with the `@_make_tool` decorator so that SmolAgents can
infer its JSON schema and invoke it during the reasoning process.  The
resulting callables are collected inside the `TOOLS` list, which is imported
by `agent_runner.py`.
"""

from typing import Any, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_executive_id,
    get_option_grant_row,
    get_price_by_id,
    multiply,
    convert_to_millions,
    get_executive_division,
    list_executives_in_division,
    average_option_count_for_year,
    max_exercise_price_year,
)

################################################################################
#                               Core wrappers                                  #
################################################################################


@_make_tool
def get_executive_id_tool(name: str) -> int:  # noqa: D401 – simple wrapper
    """Return the database primary-key identifier for an executive.

    Args:
        name: Full legal name of the executive (case-insensitive).

    Returns:
        Positive integer id if the executive exists, otherwise **0**.
    """
    return get_executive_id(name) or 0


@_make_tool
def get_option_grant_row_tool(executive_id: int, year: int) -> List[int]:
    """Fetch the stock-option grant row for the given executive and year.

    Args:
        executive_id: Numeric id obtained from ``get_executive_id_tool``.
        year: Calendar year of the grant (e.g., 2008).

    Returns:
        A two-element list ``[option_count, price_id]`` when a grant exists;
        otherwise an empty list.
    """
    row = get_option_grant_row(executive_id, year)
    return list(row) if row else []


@_make_tool
def get_price_by_id_tool(price_id: int) -> float:
    """Return the per-option exercise price for a given ``price_id``.

    Args:
        price_id: Foreign-key value referencing the ``option_prices`` table.

    Returns:
        The exercise price in USD, or **0.0** if the id does not exist.
    """
    return get_price_by_id(price_id) or 0.0


@_make_tool
def multiply_tool(a: float, b: float) -> float:  # noqa: D401
    """Multiply two numbers and return their product.

    Args:
        a: The first factor.
        b: The second factor.

    Returns:
        The mathematical product ``a * b``.
    """
    return multiply(a, b)


@_make_tool
def convert_to_millions_tool(amount: float, decimals: int = 1) -> float:
    """Convert a dollar amount to millions, rounded to the desired precision.

    Args:
        amount: Dollar amount to convert.
        decimals: Number of digits after the decimal point to keep.

    Returns:
        The amount expressed in millions of dollars, rounded accordingly.
    """
    return convert_to_millions(amount, decimals)

################################################################################
#                      Supplementary / distraction wrappers                    #
################################################################################


@_make_tool
def get_executive_division_tool(name: str) -> str:
    """Return the business division for an executive, if available.

    Args:
        name: Full legal name of the executive (case-insensitive).

    Returns:
        The division name, or an empty string if not found.
    """
    return get_executive_division(name) or ""


@_make_tool
def list_executives_in_division_tool(division: str) -> List[str]:
    """List all executives who belong to a specified division.

    Args:
        division: Name of the business division (case-insensitive).

    Returns:
        A list of executive names working in the given division.  The list is
        empty if the division does not exist or has no members.
    """
    return list_executives_in_division(division)


@_make_tool
def average_option_count_for_year_tool(year: int) -> float:
    """Compute the average size of option grants for a particular year.

    Args:
        year: Calendar year (e.g., 2008).

    Returns:
        The average ``option_count`` across all executives for *year*, or
        **0.0** if no grants exist.
    """
    return average_option_count_for_year(year) or 0.0


@_make_tool
def max_exercise_price_year_tool() -> List[Any]:
    """Return the year with the highest recorded exercise price.

    Args:
        None

    Returns:
        A two-element list ``[year, highest_price]`` indicating the year with
        the maximum exercise price and the price itself.
    """
    return list(max_exercise_price_year())

################################################################################
#                             Public registry                                  #
################################################################################

TOOLS = [
    get_executive_id_tool,
    get_option_grant_row_tool,
    get_price_by_id_tool,
    multiply_tool,
    convert_to_millions_tool,
    # supplementary / noise tools
    get_executive_division_tool,
    list_executives_in_division_tool,
    average_option_count_for_year_tool,
    max_exercise_price_year_tool,
]
