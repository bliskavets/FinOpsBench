from __future__ import annotations

"""
This module exposes the helper-functions defined in *tools_augmented.py* to
HuggingFace’s *smolagents* library.  Each function is wrapped with the
`@smolagents.tools.tool` decorator so that a JSON schema is automatically
inferred and passed to the LLM during tool-calling.

The list `TOOLS` is what `agent_runner.py` imports and feeds to the
`ToolCallingAgent`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers that actually talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    get_reserve_categories_for_year,
    get_reserve_amount,
    percentage,
    # ––– Distractor helpers (not required for the core solution) –––
    get_total_production_for_year,
    get_average_commodity_price,
    get_royalty_bracket_for_price,
)

###############################################################################
# Primary reserve-related tools – these are needed to answer the question
###############################################################################

@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year for which any reserve data exists.

    Returns:
        List[int]: Ordered list like ``[2006, 2007, 2008, 2009]``.
    """
    return list_available_fiscal_years()


@_make_tool
def get_reserve_categories_for_year_tool(year: int) -> List[str]:
    """List all reserve-change categories that have data for *year*.

    Args:
        year (int): Fiscal year of interest (e.g. ``2008``).

    Returns:
        List[str]: Category codes such as ``["beginning_of_year", "production"]``.
    """
    return get_reserve_categories_for_year(year)


@_make_tool
def get_reserve_amount_tool(year: int, category_code: str) -> float:
    """Fetch the amount (in million barrels) for a year & category.

    Args:
        year (int): Fiscal year (e.g. ``2008``).
        category_code (str): Reserve category code, e.g. ``"end_of_year"``.

    Returns:
        float: Stored amount expressed in millions of barrels (can be negative).
    """
    return get_reserve_amount(year, category_code)


@_make_tool
def percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute *numerator / denominator* as a percentage string.

    Args:
        numerator (float): Numerator value.
        denominator (float): Denominator value. Must not be zero.
        decimals (int, optional): Decimal places in output. Defaults to ``1``.

    Returns:
        str: Formatted percentage string like ``"12.3%"``.
    """
    return percentage(numerator, denominator, decimals)

###############################################################################
# Supplementary / distractor tools – exposed for completeness
###############################################################################

@_make_tool
def get_total_production_for_year_tool(year: int) -> float:
    """Return the (negative) production figure for *year*.

    Args:
        year (int): Fiscal year (e.g. ``2008``).

    Returns:
        float: Production amount in millions of barrels (negative by convention).
    """
    return get_total_production_for_year(year)


@_make_tool
def get_average_commodity_price_tool(commodity: str, start_date: str, end_date: str) -> float:
    """Average USD price for *commodity* in the given date range (decoy helper).

    Args:
        commodity (str): Commodity code, e.g. ``"WTI"``.
        start_date (str): ISO start date.
        end_date   (str): ISO end date.

    Returns:
        float: Arithmetic mean price in USD per barrel.
    """
    return get_average_commodity_price(commodity, start_date, end_date)


@_make_tool
def get_royalty_bracket_for_price_tool(oil_price_usd: float) -> Tuple[float, float]:
    """Return the `(min_rate, max_rate)` royalty bracket for *oil_price_usd*.

    Args:
        oil_price_usd (float): Hypothetical WTI price in USD per barrel.

    Returns:
        Tuple[float, float]: Corresponding minimum and maximum royalty rates.
    """
    return get_royalty_bracket_for_price(oil_price_usd)

# ---------------------------------------------------------------------------
# Public list that agent_runner.py will import
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_fiscal_years_tool,
    get_reserve_categories_for_year_tool,
    get_reserve_amount_tool,
    percentage_tool,
    # ––– Distractors –––
    get_total_production_for_year_tool,
    get_average_commodity_price_tool,
    get_royalty_bracket_for_price_tool,
]
