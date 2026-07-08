from __future__ import annotations

"""tool_proxy.py

This module exposes the exact same callable tools that exist in
`tools_augmented.py`, but wrapped with the `@tool` decorator supplied by the
*smolagents* library so that an LLM agent instantiated in **agent_runner.py**
can discover and invoke them via the OpenAI function-calling interface.

Simply import the `TOOLS` list from this file and pass it to the
`ToolCallingAgent` constructor – no other plumbing is required.
"""

from typing import List

# ---------------------------------------------------------------------------
# Domain-specific logic (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_liabilities,
    get_yearly_liability,
    get_component_liability,
    list_available_components,
    get_currency_rate,
    convert_currency,
    format_percentage,
    compute_year_over_year_change,
)

# ---------------------------------------------------------------------------
# smolagents decorator – turns ordinary callables into JSON-schema tools
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Tool wrappers
###############################################################################

@_make_tool
def list_years_with_liabilities_tool(start_year: int | None = None, end_year: int | None = None) -> List[int]:
    """Return a sorted list of years for which liability balances exist.

    Args:
        start_year: Optional lower bound year, inclusive. If ``None`` the range
            is unbounded on the lower side.
        end_year:   Optional upper bound year, inclusive. If ``None`` the range
            is unbounded on the upper side.

    Returns:
        A list of integer years meeting the criteria (ascending order).
    """
    return list_years_with_liabilities(start_year=start_year, end_year=end_year)


@_make_tool
def get_yearly_liability_tool(year: int) -> float:
    """Fetch the total indemnification & repurchase liability for *year*.

    Args:
        year: Calendar year (e.g. ``2011``).

    Returns:
        Liability balance in **millions of USD** recorded at year-end.
    """
    return get_yearly_liability(year)


@_make_tool
def get_component_liability_tool(year: int, component: str) -> float:
    """Return the liability amount for a specific portfolio component.

    Args:
        year:      Calendar year (e.g. ``2011``).
        component: Component label (e.g. ``"Residential"``).

    Returns:
        Liability amount in millions of USD for the chosen component.
    """
    return get_component_liability(year, component)


@_make_tool
def list_available_components_tool(year: int) -> List[str]:
    """List every component label present for *year* in the breakdown table.

    Args:
        year: Year whose component labels should be returned.

    Returns:
        A list of component strings (e.g. ``["Residential", "HomeEquity"]``).
    """
    return list_available_components(year)


@_make_tool
def get_currency_rate_tool(year: int, currency: str) -> float:
    """Provide the average annual FX rate (currency → USD) for *year*.

    Args:
        year:     Calendar year (e.g. ``2011``).
        currency: ISO currency code such as ``"EUR"`` or ``"GBP"``.

    Returns:
        The rate expressing 1 unit of *currency* in USD.
    """
    return get_currency_rate(year, currency)


@_make_tool
def convert_currency_tool(amount: float, from_currency: str, to_currency: str, year: int) -> float:
    """Convert *amount* from one currency to another using stored FX rates.

    Args:
        amount:        Monetary amount to convert.
        from_currency: ISO code denoting the amount's current currency.
        to_currency:   ISO code for the desired output currency.
        year:          Year whose FX rates should be applied.

    Returns:
        The converted amount expressed in *to_currency*.
    """
    return convert_currency(amount, from_currency, to_currency, year)


@_make_tool
def format_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole* rounded to *decimals* places.

    Args:
        part:     Numerator value.
        whole:    Denominator value (must be non-zero).
        decimals: Number of decimal places to include (default ``1``).

    Returns:
        A string like ``"44.2%"``.
    """
    return format_percentage(part, whole, decimals)


@_make_tool
def compute_year_over_year_change_tool(year: int) -> str:
    """Return the YoY percentage change in total liability for *year*.

    Args:
        year: Target year whose change versus the prior year is desired.

    Returns:
        Percentage change formatted with one decimal place and a trailing ``%``.
    """
    return compute_year_over_year_change(year)


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_years_with_liabilities_tool,
    get_yearly_liability_tool,
    get_component_liability_tool,
    list_available_components_tool,
    get_currency_rate_tool,
    convert_currency_tool,
    format_percentage_tool,
    compute_year_over_year_change_tool,
]
