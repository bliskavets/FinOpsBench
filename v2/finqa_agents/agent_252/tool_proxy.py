from __future__ import annotations

"""tool_proxy.py

Expose the domain-specific helper functions defined in ``tools_augmented.py``
through *smolagents*' structured tool-calling interface.  Each wrapper is
annotated with ``@_make_tool`` so that the function signature and docstring
are converted into a JSON schema that modern chat-models (and the
*smolagents* library) can understand.

The list named ``TOOLS`` is what ``agent_runner.py`` imports – keep it in
sync with the wrappers defined below.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    add_list,
    add_two_numbers,
    calculate_percentage,
    get_amount_for_item_year,
    get_total_cash_collateral,
    get_total_income_statement,  # distraction / decoy
    list_items_by_category,
)

###############################################################################
# Core tools – **required** to solve the task                                 #
###############################################################################


@_make_tool
def get_amount_for_item_year_tool(item_name: str, year: int = 2010) -> float:  # noqa: D401
    """Return the amount (in millions of USD) for *item_name* in *year*.

    Args:
        item_name: Exact balance-sheet item name to look up (e.g.
            "cash performance bonds").
        year: Calendar year for which the amount is requested.  Defaults to
            ``2010``.

    Returns:
        The amount expressed in **millions of USD**.
    """

    return get_amount_for_item_year(item_name, year)


@_make_tool
def get_total_cash_collateral_tool(year: int = 2010) -> float:  # noqa: D401
    """Return the pre-computed total of all cash-collateral components.

    Args:
        year: Calendar year for which the total is requested.  Defaults to
            ``2010``.

    Returns:
        Total cash collateral for the specified year, in **millions of USD**.
    """

    return get_total_cash_collateral(year)


@_make_tool
def list_items_by_category_tool(category: str, year: int = 2010) -> Dict[str, float]:  # noqa: D401
    """List every item that belongs to *category* together with its amount.

    Args:
        category: Category name (e.g. ``"collateral_component"``).
        year: Calendar year of interest.  Defaults to ``2010``.

    Returns:
        A mapping ``{item_name: amount_in_millions}``.
    """

    return list_items_by_category(category, year)


@_make_tool
def add_two_numbers_tool(value1: float, value2: float) -> float:  # noqa: D401
    """Add two numbers and return their sum.

    Args:
        value1: First numeric operand.
        value2: Second numeric operand.

    Returns:
        The result of ``value1 + value2``.
    """

    return add_two_numbers(value1, value2)


@_make_tool
def add_list_tool(values: List[float]) -> float:  # noqa: D401
    """Return the arithmetic sum of all numbers in *values*.

    Args:
        values: List of numeric values (floats or ints).

    Returns:
        Sum of the provided *values*.
    """

    return add_list(values)


@_make_tool
def calculate_percentage_tool(
    numerator: float,
    denominator: float,
    decimals: int = 1,
) -> str:  # noqa: D401
    """Compute ``numerator / denominator * 100`` formatted as a percentage.

    Args:
        numerator: Numerator of the fraction.
        denominator: Denominator of the fraction.  Must be non-zero.
        decimals: Number of digits after the decimal point in the formatted
            output.  Defaults to ``1``.

    Returns:
        Percentage string with the requested precision and a trailing ``%``
        sign (e.g. ``"97.7%"``).
    """

    return calculate_percentage(numerator, denominator, decimals)

###############################################################################
# Supplementary / distraction tool                                            #
###############################################################################


@_make_tool
def get_total_income_statement_tool(year: int = 2010) -> float:  # noqa: D401
    """Return the aggregate amount of income-statement items (irrelevant tool).

    Args:
        year: Calendar year for which the total is requested.  Defaults to
            ``2010``.

    Returns:
        Total of income-statement category items for the specified year,
        in **millions of USD**.
    """

    return get_total_income_statement(year)

###############################################################################
# Public list of tools used by `agent_runner.py`                              #
###############################################################################

TOOLS = [
    get_amount_for_item_year_tool,
    get_total_cash_collateral_tool,
    list_items_by_category_tool,
    add_two_numbers_tool,
    add_list_tool,
    calculate_percentage_tool,
    get_total_income_statement_tool,  # decoy
]
