from __future__ import annotations

"""tool_proxy.py

Thin proxy that exposes the same helper functions defined in *tools_augmented.py*
through the @_make_tool decorator expected by HuggingFace’s *smolagents*.
The list `TOOLS` is what `agent_runner.py` imports and passes to the
ToolCallingAgent.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_venture_types,
    list_debt_categories,
    list_available_currencies,
    get_total_debt_billion,
    get_company_share_debt_billion,
    calculate_percentage,
    convert_currency,
)

###############################################################################
# Wrapper helpers – add schemas recognised by *smolagents*                    #
###############################################################################

@_make_tool
def list_venture_types_tool() -> List[str]:
    """Return all distinct *venture_type* labels present in the database.

    Returns:
        Alphabetically-sorted list of venture_type strings.
    """

    return list_venture_types()


@_make_tool
def list_debt_categories_tool() -> List[str]:
    """Return all distinct *debt_category* labels present in the database.

    Returns:
        Alphabetically-sorted list of debt_category strings.
    """

    return list_debt_categories()


@_make_tool
def list_available_currencies_tool(*, as_of_date: str, venture_type: str, debt_category: str) -> List[str]:
    """List ISO currency codes for which TOTAL-debt figures exist for the given
    (date × venture_type × debt_category) slice.

    Args:
        as_of_date: Statement date in ISO format (YYYY-MM-DD).
        venture_type: E.g. "unconsolidated".
        debt_category: E.g. "aggregate".

    Returns:
        Sorted list of ISO currency codes (e.g. ["USD", "CAD"]).
    """

    return list_available_currencies(as_of_date, venture_type, debt_category)


@_make_tool
def get_total_debt_billion_tool(*, venture_type: str, as_of_date: str, debt_category: str = "aggregate", currency: str = "USD") -> Optional[float]:
    """Fetch the TOTAL debt for the requested slice (in **billions**).

    Args:
        venture_type: Joint-venture class.
        as_of_date: Statement date (YYYY-MM-DD).
        debt_category: Debt category (default "aggregate").
        currency: ISO currency code (default "USD").

    Returns:
        Float amount in billions, or **None** if the record is missing.
    """

    return get_total_debt_billion(venture_type, as_of_date, debt_category, currency)


@_make_tool
def get_company_share_debt_billion_tool(*, venture_type: str, as_of_date: str, debt_category: str = "aggregate", currency: str = "USD") -> Optional[float]:
    """Fetch the COMPANY-SHARE portion of the debt for the requested slice (in billions).

    Args:
        venture_type: Joint-venture class.
        as_of_date: Statement date (YYYY-MM-DD).
        debt_category: Debt category (default "aggregate").
        currency: ISO currency code (default "USD").

    Returns:
        Float amount in billions, or **None** if missing.
    """

    return get_company_share_debt_billion(venture_type, as_of_date, debt_category, currency)


@_make_tool
def calculate_percentage_tool(*, numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return `numerator / denominator * 100` formatted with a trailing "%".

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
        decimals: Number of decimal places to round to (default 1).

    Returns:
        Percentage string, e.g. "39.1%".
    """

    return calculate_percentage(numerator, denominator, decimals)


@_make_tool
def convert_currency_tool(*, amount: float, from_currency: str, to_currency: str, as_of_date: str) -> float:
    """Convert *amount* between two currencies using a static FX table.

    Args:
        amount: Numeric amount to convert.
        from_currency: Source ISO code (e.g. "CAD").
        to_currency: Target ISO code (e.g. "USD").
        as_of_date: Valuation date in ISO format (YYYY-MM-DD).

    Returns:
        Converted amount rounded to 4 decimal places.
    """

    return convert_currency(amount, from_currency, to_currency, as_of_date)

###############################################################################
# Public list of tools expected by agent_runner.py                            #
###############################################################################

TOOLS = [
    list_venture_types_tool,
    list_debt_categories_tool,
    list_available_currencies_tool,
    get_total_debt_billion_tool,
    get_company_share_debt_billion_tool,
    calculate_percentage_tool,
    convert_currency_tool,
]