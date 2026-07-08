from __future__ import annotations

"""Proxy module that exposes the *same* tool functions defined in
`tools_augmented.py`, but wrapped with the `@tool` decorator from the
`smolagents` library so that they can be consumed by `agent_runner.py`.

The decorated callables are gathered into the public `TOOLS` list which the
runner expects to import.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_quarter_balance,
    list_quarterly_balances,
    year_end_balance,
    calculate_percentage_increase,
    format_percentage,
    total_executive_salary,
    average_quarterly_balance,
)

###############################################################################
# Core tools required for the task
###############################################################################


@_make_tool
def get_quarter_balance_tool(year: int, quarter: int) -> int:
    """Return the accumulated-depreciation balance for a given fiscal period.

    Args:
        year: Fiscal year (e.g. ``2009``).
        quarter: Fiscal quarter **1-4** where ``4`` represents year-end.

    Returns:
        Balance expressed in *thousands* of US dollars.
    """

    return get_quarter_balance(year, quarter)


@_make_tool
def list_quarterly_balances_tool(year: int) -> List[int]:
    """Return the four quarterly balances for *year* in chronological order.

    Args:
        year: Fiscal year (e.g. ``2010``).

    Returns:
        A list with Q1→Q4 balances (in thousands of dollars).
    """

    return list_quarterly_balances(year)


@_make_tool
def year_end_balance_tool(year: int) -> int:
    """Convenience wrapper that provides the **Q4** balance for *year*.

    Args:
        year: Fiscal year to query.

    Returns:
        Year-end balance (in thousands of dollars).
    """

    return year_end_balance(year)


@_make_tool
def calculate_percentage_increase_tool(
    start_value: float, end_value: float, precision: int = 4
) -> float:
    """Compute the percentage increase from *start_value* to *end_value*.

    Args:
        start_value: Beginning amount.
        end_value: Ending amount.
        precision: Decimal places to round to (default ``4``).

    Returns:
        Percentage increase rounded to *precision* decimals.
    """

    return calculate_percentage_increase(start_value, end_value, precision)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 2) -> str:
    """Format *value* as a human-readable percentage string.

    Args:
        value: Numeric percentage (e.g. ``10.3456``).
        decimals: Number of decimal places – default ``2``.

    Returns:
        Formatted string such as ``"10.35%"``.
    """

    return format_percentage(value, decimals)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def total_executive_salary_tool(year: int) -> int:
    """Return total executive salaries for *year* (decoy function).

    Args:
        year: Fiscal year.

    Returns:
        Aggregate salary in thousands of dollars.
    """

    return total_executive_salary(year)


@_make_tool
def average_quarterly_balance_tool(year: int) -> float:
    """Return the average quarterly balance for *year* (decoy function).

    Args:
        year: Fiscal year.

    Returns:
        Average of the four quarterly balances (in thousands).
    """

    return average_quarterly_balance(year)

###############################################################################
# Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    get_quarter_balance_tool,
    list_quarterly_balances_tool,
    year_end_balance_tool,
    calculate_percentage_increase_tool,
    format_percentage_tool,
    total_executive_salary_tool,  # decoy
    average_quarterly_balance_tool,  # decoy
]
