from __future__ import annotations

"""tool_proxy.py – exposes the finance-domain helper functions as *smolagents* tools.

The agent_runner.py script expects an importable module named ``tool_proxy`` that
provides a single variable – ``TOOLS`` – holding a list of *smolagents* Tool
objects.  Each Tool is a thin wrapper around a function defined in
``tools_augmented.py``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_metric_amount,
    calculate_net_rental_expense,
    list_metrics_for_year,
    calculate_percentage_change,
    format_percentage,
    get_random_expense,
)

###############################################################################
# Thin wrappers turning raw Python callables into *smolagents* Tool objects   #
###############################################################################


@_make_tool
def get_metric_amount_tool(metric: str, year: int, currency: str = "USD") -> int:  # noqa: D401
    """Return the stored amount (in thousands USD) for the given metric & year.

    Args:
        metric:  Metric name as stored in the DB (e.g., "gross_rental_expense").
        year:    Fiscal year (e.g., 2003).
        currency: ISO currency code, default is "USD".

    Returns:
        Integer amount (thousands of USD) corresponding to the metric/year.
    """

    return get_metric_amount(metric, year, currency)


@_make_tool
def calculate_net_rental_expense_tool(year: int) -> int:  # noqa: D401
    """Compute *net* rental expense for the specified fiscal year.

    Args:
        year: Fiscal year.

    Returns:
        Net rental expense (thousands of USD).
    """

    return calculate_net_rental_expense(year)


@_make_tool
def list_metrics_for_year_tool(year: int) -> List[str]:  # noqa: D401
    """List all metric names available for a given fiscal year (exploratory helper).

    Args:
        year: Fiscal year.

    Returns:
        List of metric names present in the database for that year.
    """

    return list_metrics_for_year(year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401,E501
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value to compare against the baseline.

    Returns:
        Percentage change expressed as a floating-point number.
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 0) -> str:  # noqa: D401
    """Format a numeric percentage with an explicit sign and trailing "%".

    Args:
        value: Numeric percentage to format.
        decimals: Number of decimal places to keep (default 0).

    Returns:
        Formatted percentage string, e.g. "-6%" or "+3.5%".
    """

    return format_percentage(value, decimals)


@_make_tool
def get_random_expense_tool(year: int) -> int:  # noqa: D401
    """Return a random expense figure for the given year (pure distraction)."

    Args:
        year: Fiscal year.

    Returns:
        Randomly selected expense amount (thousands of USD).
    """

    return get_random_expense(year)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    get_metric_amount_tool,
    calculate_net_rental_expense_tool,
    list_metrics_for_year_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    get_random_expense_tool,  # intentionally included as a distraction
]
