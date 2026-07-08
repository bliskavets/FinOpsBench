from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-finance helper functions in *tools_augmented.py* as
callable JSON-schema tools for the *smolagents* runtime used inside
``agent_runner.py``.

Each wrapper is a very thin shim whose sole purpose is to:
  1. Attach the ``@_make_tool`` decorator so smolagents can register it.
  2. Provide complete type hints and a docstring that fully documents every
     argument and the return value – this is required so that smolagents can
     auto-derive the JSON schema for tool calling.

NOTE:  If **any** parameter listed in the function signature lacks a
corresponding description in the "Args:" section of the docstring,
smolagents will raise a ``DocstringParsingException``.  Be meticulous!
"""

from typing import Dict, Any, List  # imported only for type annotations

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* logic from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_quarter as _lookup_quarter,
    fetch_price_for_quarter as _fetch_price_for_quarter,
    fetch_daily_closing_price as _fetch_daily_closing_price,
    calculate_percentage_growth as _calculate_percentage_growth,
    calculate_absolute_change as _calculate_absolute_change,  # decoy
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def lookup_quarter(year: int, quarter_label: str) -> Dict[str, Any]:
    """Return metadata for a specific calendar quarter.

    Args:
        year: Four-digit calendar year (e.g., 2006).
        quarter_label: One of "Q1", "Q2", "Q3", or "Q4".

    Returns:
        Dictionary with keys ``id``, ``year``, ``quarter_label``,
        ``start_date`` and ``end_date``.
    """

    return _lookup_quarter(year, quarter_label)


@_make_tool
def fetch_price_for_quarter(
    quarter_id: int,
    share_class_symbol: str,
    stat: str = "high",
) -> float:
    """Return the *high* (default) or *low* price for a share class in a quarter.

    Args:
        quarter_id: Primary-key value obtained from :pyfunc:`lookup_quarter`.
        share_class_symbol: Stock class symbol, e.g., "A".
        stat: Either "high" or "low". Defaults to "high".

    Returns:
        The requested price as a float.
    """

    return _fetch_price_for_quarter(quarter_id, share_class_symbol, stat=stat)


@_make_tool
def fetch_daily_closing_price(trade_date: str, share_class_symbol: str) -> float:
    """Return the closing share price for a given date and share class.

    Args:
        trade_date: ISO-formatted date string (``YYYY-MM-DD``).
        share_class_symbol: Stock class symbol, e.g., "A".

    Returns:
        Closing price as a float.
    """

    return _fetch_daily_closing_price(trade_date, share_class_symbol)


@_make_tool
def calculate_percentage_growth(
    initial_price: float,
    final_price: float,
    precision: int = 1,
) -> float:
    """Compute the percentage growth between two prices.

    Args:
        initial_price: Starting price (denominator).
        final_price: Ending price (numerator).
        precision: Number of decimal places to round to. Defaults to 1.

    Returns:
        Percentage growth rounded to ``precision`` decimals.
    """

    return _calculate_percentage_growth(initial_price, final_price, precision=precision)


# ---------------------------------------------------------------------------
# Decoy helper (not needed for the optimal reasoning chain but included for
# completeness so that the exported TOOLS list mirrors tools_augmented.py).
# ---------------------------------------------------------------------------
@_make_tool
def calculate_absolute_change(initial_price: float, final_price: float) -> float:
    """Return the absolute (non-percentage) price change between two prices.

    Args:
        initial_price: Starting price.
        final_price: Ending price.

    Returns:
        Absolute change rounded to two decimal places.
    """

    return _calculate_absolute_change(initial_price, final_price)


# ---------------------------------------------------------------------------
# Public registry consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    lookup_quarter,
    fetch_price_for_quarter,
    fetch_daily_closing_price,
    calculate_percentage_growth,
    calculate_absolute_change,
]