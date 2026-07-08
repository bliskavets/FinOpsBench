from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions defined in ``tools_augmented.py``
through the `@smolagents.tools.tool` decorator so they can be consumed by the
``agent_runner.py`` script.

IMPORTANT:  *smolagents* validates that every argument appearing in the Python
signature is *also* documented in the docstring.  If a parameter is omitted the
library raises ``DocstringParsingException`` at import time.  Therefore every
wrapper below contains an explicit **Args** section that lists *all* function
parameters.
"""

from typing import List

from tools_augmented import (
    list_expense_categories,
    list_fiscal_years,
    get_expense_amount_cents,
    cents_to_millions,
    calculate_percentage_growth,
    format_percentage,
    get_total_expenses_for_year,
    get_random_finance_quote,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – required for the primary audit question                        #
###############################################################################


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return every distinct expense or income category contained in the DB.

    Args:
        None
    Returns:
        A list of category names (strings) in alphabetical order.
    """

    return list_expense_categories()


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years for which data are available.

    Args:
        None
    Returns:
        A sorted list of fiscal years, e.g. ``[2014, 2015, 2016]``.
    """

    return list_fiscal_years()


@_make_tool
def get_expense_amount_cents_tool(category: str, year: int) -> int:
    """Fetch the signed amount – in cents – for a *category* in a given *year*.

    Args:
        category: Exact category name as returned by ``list_expense_categories``.
        year: Fiscal year of interest (e.g. ``2015``).
    Returns:
        Monetary amount in **cents** (expenses negative, income positive).
    """

    return get_expense_amount_cents(category, year)


@_make_tool
def cents_to_millions_tool(amount_cents: int, absolute: bool = True) -> float:
    """Convert ``amount_cents`` into *millions of dollars*.

    Args:
        amount_cents: Monetary amount expressed in cents.
        absolute: When ``True`` (default) the absolute magnitude is returned;
            when ``False`` the original sign is preserved.
    Returns:
        The amount expressed in millions of USD.
    """

    return cents_to_millions(amount_cents, absolute=absolute)


@_make_tool
def calculate_percentage_growth_tool(previous_value: float, current_value: float) -> float:
    """Compute the percentage change from ``previous_value`` to ``current_value``.

    Args:
        previous_value: Baseline numeric value.
        current_value: New numeric value that is being compared to the baseline.
    Returns:
        Percentage growth/decline computed as ``((current - previous) / |previous|) * 100``.
    """

    return calculate_percentage_growth(previous_value, current_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric *value* as a percentage string with a fixed precision.

    Args:
        value: Numeric percentage, e.g. ``15.386``.
        decimals: Desired number of decimal places (default ``1``).
    Returns:
        Formatted string such as ``"15.4%"``.
    """

    return format_percentage(value, decimals=decimals)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution     #
###############################################################################


@_make_tool
def get_total_expenses_for_year_tool(year: int) -> float:
    """Return the aggregate magnitude (in millions) of *all* expense categories
    for the specified fiscal year.

    Args:
        year: Fiscal year (e.g. ``2016``).
    Returns:
        Absolute value of total expenses, expressed in millions of USD.
    """

    return get_total_expenses_for_year(year)


@_make_tool
def get_random_finance_quote_tool() -> str:
    """Return a random motivational finance quote (purely decorative).

    Args:
        None
    Returns:
        A short finance-related quotation.
    """

    return get_random_finance_quote()

###############################################################################
# Public list consumed by `agent_runner.py`                                   #
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    list_fiscal_years_tool,
    get_expense_amount_cents_tool,
    cents_to_millions_tool,
    calculate_percentage_growth_tool,
    format_percentage_tool,
    get_total_expenses_for_year_tool,
    get_random_finance_quote_tool,
]

__all__ = ["TOOLS"]