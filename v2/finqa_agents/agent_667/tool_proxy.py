from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in *tools_augmented.py* as smolagents
Tool objects so that *agent_runner.py* can import a ready-made ``TOOLS`` list.

The only responsibility of this module is to wrap each raw callable with the
``@tool`` decorator (aliased here as ``_make_tool``) **without** adding any
additional business logic.  Comprehensive docstrings are provided because the
smolagents JSON-schema generator requires every argument and return value to be
properly documented.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the synthetic finance toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_yearly_beginning_balance,
    fetch_yearly_ending_balance,
    fetch_month_end_balance,
    add_numbers,
    divide,
    get_closing_price,
)

###############################################################################
# Wrapper functions – one thin wrapper per underlying helper
###############################################################################


@_make_tool
def fetch_yearly_beginning_balance_tool(year: int) -> float:
    """Return the shares outstanding (in millions) at the very *start* of *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        Number of shares outstanding as of **1-January** of *year* expressed in
        millions of shares.
    """
    return fetch_yearly_beginning_balance(year)


@_make_tool
def fetch_yearly_ending_balance_tool(year: int) -> float:
    """Return the shares outstanding (in millions) at the very *end* of *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        Number of shares outstanding as of **31-December** of *year* expressed
        in millions of shares.
    """
    return fetch_yearly_ending_balance(year)


@_make_tool
def fetch_month_end_balance_tool(year: int, month: int) -> float:
    """Return the shares outstanding (in millions) on the last day of a month.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).
        month: Month number (``1`` = January, …, ``12`` = December).

    Returns:
        Shares outstanding on the **month-end** date expressed in millions of
        shares.
    """
    return fetch_month_end_balance(year, month)


@_make_tool
def add_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of the supplied numbers.

    Args:
        values: A non-empty list of numeric values to be added together.

    Returns:
        The numeric sum ``sum(values)``.
    """
    return add_numbers(values)


@_make_tool
def divide_tool(value: float, divisor: float) -> float:
    """Divide *value* by *divisor* and return the quotient.

    Args:
        value: Numerator of the division.
        divisor: Denominator of the division (must be non-zero).

    Returns:
        The quotient ``value / divisor``.
    """
    return divide(value, divisor)


@_make_tool
def get_closing_price_tool(iso_date: str) -> float:
    """Return the (synthetic) closing share price for the given trading day.

    Args:
        iso_date: Trading-day date in ISO format (``YYYY-MM-DD``).

    Returns:
        Closing share price for *iso_date* in USD.
    """
    return get_closing_price(iso_date)


###############################################################################
# Public list of Tool objects required by agent_runner.py
###############################################################################

TOOLS = [
    fetch_yearly_beginning_balance_tool,
    fetch_yearly_ending_balance_tool,
    fetch_month_end_balance_tool,
    add_numbers_tool,
    divide_tool,
    get_closing_price_tool,  # Distractor – intentionally exposed
]
