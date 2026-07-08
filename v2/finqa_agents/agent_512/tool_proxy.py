from __future__ import annotations

"""tool_proxy.py
------------------
This module exposes the *tools* defined in tools_augmented.py to the
smolagents framework by wrapping each callable with the
`@smolagents.tools.tool` decorator.  The decorated callables are collected in
`TOOLS`, which is imported by *agent_runner.py*.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific raw functions (imported from the synthetic environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id,
    list_available_years,
    get_base_percentage,
    get_adjustments,
    sum_numbers,
    compute_percentage_change,
    format_as_percent,
    get_effective_percentage,
    get_environmental_tax_credit_impact,
)

# ---------------------------------------------------------------------------
# Thin wrappers decorated for smolagents
# ---------------------------------------------------------------------------


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal identifier of a tax-rate category.

    Args:
        category_name: Human-readable name of the category (case-insensitive).

    Returns:
        Integer identifier that maps to *category_name* inside the database.
    """
    return get_category_id(category_name)


@_make_tool
def list_available_years_tool(category_name: str) -> List[int]:
    """List all fiscal years that have *base* data for a given category.

    Args:
        category_name: Tax-rate category whose years should be listed.

    Returns:
        List of years, e.g. ``[2001, 2002, 2003]``.
    """
    return list_available_years(category_name)


@_make_tool
def get_base_percentage_tool(category_name: str, year: int) -> float:
    """Fetch the *base* percentage (before adjustments) for a category/year.

    Args:
        category_name: Tax-rate category.
        year: Fiscal year of interest.

    Returns:
        The stored base percentage value.
    """
    return get_base_percentage(category_name, year)


@_make_tool
def get_adjustments_tool(category_name: str, year: int) -> List[float]:
    """Retrieve all adjustment values applied to a category in a year.

    Args:
        category_name: Tax-rate category.
        year: Fiscal year.

    Returns:
        List of numeric adjustment amounts (may be empty).
    """
    return get_adjustments(category_name, year)


@_make_tool
def sum_numbers_tool(values: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: Iterable of ``int`` or ``float`` values.

    Returns:
        Sum of *values* as a float.
    """
    return sum_numbers(values)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        old_value: Baseline value (denominator).
        new_value: New value (numerator).

    Returns:
        Percentage change.  Negative values denote a decrease.
    """
    return compute_percentage_change(old_value, new_value)


@_make_tool
def format_as_percent_tool(value: float, decimals: int = 1) -> str:
    """Format a float as a percent string.

    Args:
        value: Numeric value to format.
        decimals: Digits after the decimal point (default 1).

    Returns:
        String such as "-43.6%".
    """
    return format_as_percent(value, decimals)


@_make_tool
def get_effective_percentage_tool(category_name: str, year: int) -> float:
    """Return *base + adjustments* for a category/year in one call.

    Args:
        category_name: Tax-rate category.
        year: Fiscal year.

    Returns:
        Effective percentage value.
    """
    return get_effective_percentage(category_name, year)


@_make_tool
def get_environmental_tax_credit_impact_tool(year: int) -> float:
    """Return the environmental tax-credit impact (mainly noise).

    Args:
        year: Fiscal year.

    Returns:
        Randomly generated environmental tax credit impact figure.
    """
    return get_environmental_tax_credit_impact(year)


# ---------------------------------------------------------------------------
# The list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_category_id_tool,
    list_available_years_tool,
    get_base_percentage_tool,
    get_adjustments_tool,
    sum_numbers_tool,
    compute_percentage_change_tool,
    format_as_percent_tool,
    get_effective_percentage_tool,
    get_environmental_tax_credit_impact_tool,  # decoy / distraction
]
