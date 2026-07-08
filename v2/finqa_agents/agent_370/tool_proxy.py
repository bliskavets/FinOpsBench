from __future__ import annotations

"""tool_proxy.py – Wrap the low-level helpers in *tools_augmented.py* with the
@tool decorator required by HuggingFace’s *smolagents* so that an LLM can call
them.  The decorated callables are gathered in ``TOOLS`` which
``agent_runner.py`` imports and passes to ``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    add_numbers,
    convert_amount,
    get_currency_multiplier_to_usd,
    get_segment_earnings_million_usd,
    get_segment_id_by_name,
    list_all_segment_names,
)

###############################################################################
# Core tools – required to solve the benchmark question
###############################################################################


@_make_tool
def get_segment_id_by_name_tool(segment_name: str) -> int:
    """Return the internal numeric identifier that corresponds to a business
    segment name.

    Args:
        segment_name: Human-readable label of the business segment
            (case-insensitive), e.g. "BlackRock" or "Treasury Services".

    Returns:
        The surrogate primary-key integer that uniquely identifies the
        requested segment inside the finance database.
    """

    return get_segment_id_by_name(segment_name)


@_make_tool
def get_segment_earnings_million_usd_tool(segment_id: int, fiscal_year: int) -> int:
    """Fetch the earnings (in **millions of US dollars**) for the given segment
    and fiscal year.

    Args:
        segment_id: The internal numeric identifier obtained via
            ``get_segment_id_by_name_tool``.
        fiscal_year: Four-digit calendar year, e.g. ``2011``.

    Returns:
        An integer representing the earnings for the specified segment and
        year, expressed in millions of US dollars. The value can be negative
        if the segment incurred a loss.
    """

    return get_segment_earnings_million_usd(segment_id, fiscal_year)


@_make_tool
def add_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of all integers supplied in *numbers*.

    Args:
        numbers: List with one or more integers to be added together.

    Returns:
        The numeric sum of the provided integers.
    """

    return add_numbers(numbers)

###############################################################################
# Supplementary / distraction tools – not required for the golden path
###############################################################################


@_make_tool
def list_all_segment_names_tool() -> List[str]:
    """List every business-segment name stored in the database.

    Args:
        None

    Returns:
        A lexicographically-sorted list with the official names of all
        business segments available in the database.
    """

    return list_all_segment_names()


@_make_tool
def get_currency_multiplier_to_usd_tool(currency_code: str) -> float:
    """Return the stored multiplier that converts a currency into US dollars.

    Args:
        currency_code: Three-letter ISO currency code such as "EUR" or "GBP".

    Returns:
        The multiplier that, when multiplied by an amount expressed in the
        foreign currency, yields the equivalent amount in US dollars.
    """

    return get_currency_multiplier_to_usd(currency_code)


@_make_tool
def convert_amount_tool(amount_native: float, currency_code: str) -> float:
    """Convert *amount_native* from *currency_code* into US dollars.

    Args:
        amount_native: Monetary amount denominated in the foreign currency.
        currency_code: Three-letter ISO currency code corresponding to
            *amount_native* (e.g. "EUR").

    Returns:
        The equivalent amount expressed in US dollars.
    """

    return convert_amount(amount_native, currency_code)

###############################################################################
# Public registry – consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_segment_id_by_name_tool,
    get_segment_earnings_million_usd_tool,
    add_numbers_tool,
    list_all_segment_names_tool,
    get_currency_multiplier_to_usd_tool,
    convert_amount_tool,
]
