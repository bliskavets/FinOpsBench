from __future__ import annotations

"""tool_proxy.py

This module exposes the domain-specific helper functions defined in
``tools_augmented.py`` as *smolagents* Tools so that they can be consumed by
``agent_runner.py`` (or any other smolagents-based harness).

The public surface of the file is a single variable – ``TOOLS`` – which is the
ordered list of wrapped Tool objects.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_fund_categories,
    get_quarterly_fair_values,
    compute_sum,
    compute_difference,
    absolute_value,
    get_macro_indicator,
    get_fx_rate,
)

###############################################################################
# Core tools – required for the optimal solution path                         #
###############################################################################

@_make_tool
def list_all_fund_categories_tool() -> List[str]:
    """Return every fund-category name stored in the finance database."""

    return list_all_fund_categories()


@_make_tool
def get_quarterly_fair_values_tool(category: str, year: int) -> List[float]:
    """Return the four quarterly fair-value figures (in millions) for a
    given *category* and fiscal *year*.

    Args:
        category: Fund category name (e.g. "private_equity").
        year: Fiscal year (e.g. 2012).
    Returns:
        A list of exactly four floats representing Q1–Q4 fair-value amounts.
    """

    return get_quarterly_fair_values(category, year)


@_make_tool
def compute_sum_tool(values: List[Union[int, float]]) -> float:
    """Compute the arithmetic sum of ``values``.

    Args:
        values: List of numeric values.
    Returns:
        Sum of the list as float.
    """

    return compute_sum(values)


@_make_tool
def compute_difference_tool(a: Union[int, float], b: Union[int, float]) -> float:
    """Return the simple difference *a − b*.

    Args:
        a: First operand.
        b: Second operand.
    Returns:
        Result of the subtraction as float (can be negative).
    """

    return compute_difference(a, b)


@_make_tool
def absolute_value_tool(x: Union[int, float]) -> float:
    """Return the absolute value of *x*.

    Args:
        x: Numeric input.
    Returns:
        ``abs(x)`` as float.
    """

    return absolute_value(x)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal answer       #
###############################################################################

@_make_tool
def get_macro_indicator_tool(year: int, name: str) -> float:
    """Fetch a macro-economic indicator value (distractor).

    Args:
        year: Calendar year.
        name: Indicator name (e.g. "GDP_GROWTH").
    Returns:
        Indicator value as float.
    """

    return get_macro_indicator(year, name)


@_make_tool
def get_fx_rate_tool(year: int, pair: str) -> float:
    """Return the annual average FX rate for a currency pair (distractor).

    Args:
        year: Calendar year.
        pair: Currency pair code such as "EUR/USD".
    Returns:
        FX rate as float.
    """

    return get_fx_rate(year, pair)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_all_fund_categories_tool,
    get_quarterly_fair_values_tool,
    compute_sum_tool,
    compute_difference_tool,
    absolute_value_tool,
    # Distraction / supplementary tools
    get_macro_indicator_tool,
    get_fx_rate_tool,
]
