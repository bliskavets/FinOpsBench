from __future__ import annotations

"""tool_proxy.py

This module exposes the **TOOLS** list expected by *agent_runner.py*.
Each entry is a wrapper around a function defined in *tools_augmented.py*,
decorated with ``@smolagents.tools.tool`` so that a *smolagents* LLM agent
can discover and invoke the functionality.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_target_companies,
    get_acquisition_codes_by_target,
    list_valuation_items,
    get_item_fair_value,
    convert_currency,
    calculate_percentage,
)

###############################################################################
# Wrapper helpers – one per underlying domain-specific function               #
###############################################################################

@_make_tool
def list_target_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all target-company names."""

    return list_target_companies()


@_make_tool
def get_acquisition_codes_by_target_tool(target_company_name: str) -> List[str]:
    """Return acquisition code(s) matching *target_company_name* (case-insensitive).

    Args:
        target_company_name: Partial or full company name to search for.
    Returns:
        List of acquisition codes (e.g. ["LLY-ICOS"]).
    """

    return get_acquisition_codes_by_target(target_company_name)


@_make_tool
def list_valuation_items_tool(acquisition_code: str, category: Optional[str] = None) -> List[str]:
    """List valuation-item names recorded for *acquisition_code*.

    Args:
        acquisition_code: Internal identifier like "LLY-ICOS".
        category: Optional category filter (e.g. "taxes").  Pass *None* to
            disable filtering.
    Returns:
        Alphabetically-sorted list of valuation-item names.
    """

    return list_valuation_items(acquisition_code, category)


@_make_tool
def get_item_fair_value_tool(acquisition_code: str, item_name: str) -> Optional[float]:
    """Retrieve the fair value (USD millions) of *item_name* for *acquisition_code*.

    Args:
        acquisition_code: Acquisition code.
        item_name: Exact valuation-item name.
    Returns:
        Fair-value number or *None* if not found.
    """

    return get_item_fair_value(acquisition_code, item_name)


@_make_tool
def convert_currency_tool(amount: float, from_code: str, to_code: str) -> float:
    """Convert *amount* from *from_code* currency into *to_code* currency.

    Args:
        amount: Numeric amount to convert.
        from_code: ISO currency code of the input amount (e.g. "USD").
        to_code: ISO currency code of the desired output (e.g. "EUR").
    Returns:
        Converted amount (float).
    """

    return convert_currency(amount, from_code, to_code)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Compute *numerator / denominator × 100* and format as a percentage string.

    Args:
        numerator: Numerator value.
        denominator: Denominator value.
        decimals: Number of decimal places (default = 1).
    Returns:
        Percentage string (e.g. "17.4%").
    """

    return calculate_percentage(numerator, denominator, decimals)

###############################################################################
# The list consumed by *agent_runner.py*                                      #
###############################################################################

TOOLS = [
    list_target_companies_tool,
    get_acquisition_codes_by_target_tool,
    list_valuation_items_tool,
    get_item_fair_value_tool,
    convert_currency_tool,
    calculate_percentage_tool,
]