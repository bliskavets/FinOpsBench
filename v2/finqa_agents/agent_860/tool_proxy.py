from __future__ import annotations

"""tool_proxy.py
This module exposes the domain-specific helper functions defined in
`tools_augmented.py` as *smolagents*-compatible tools.  Each public wrapper is
adorned with the `@_make_tool` decorator so that **smolagents** can auto-
generate the JSON schema it needs for function-calling.  The decorated
functions are collected in the `TOOLS` list which `agent_runner.py` imports.

NOTE:  *smolagents* performs a very strict docstring-to-signature validation
when constructing a tool.  Every argument appearing in the signature **must**
be documented in the docstring (under an "Args:" section).  If a parameter is
missing from the docstring the library raises a `DocstringParsingException`.
The initial attempt omitted some descriptions, causing an import-time crash.
This version adds the required docstring details for **all** parameters so
that the tools load correctly.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_company_symbols,
    get_company_name,
    get_available_years_for_company,
    get_average_repurchase_price,
    compute_percentage_change,
    list_quarterly_dividends,
    get_year_with_highest_avg_price,
)

###############################################################################
#                              🔧  Core tools  🔧                             #
###############################################################################


@_make_tool
def list_all_company_symbols_tool() -> List[str]:
    """Return every ticker symbol stored in the synthetic database.

    Args:
    Returns:
        A list of ticker symbols sorted alphabetically, e.g. ``["AAPL", "SLB"]``.
    """

    return list_all_company_symbols()


@_make_tool
def get_company_name_tool(symbol: str) -> str:  # noqa: D401
    """Return the legal company name for a given ticker symbol.

    Args:
        symbol: Stock-market ticker (e.g. ``"SLB"``).

    Returns:
        The company’s full human-readable name (e.g. ``"Schlumberger Limited"``).
    """

    return get_company_name(symbol)


@_make_tool
def get_available_years_for_company_tool(symbol: str) -> List[int]:
    """List all calendar years that have share-repurchase data for *symbol*.

    Args:
        symbol: Company ticker symbol for which to retrieve available years.

    Returns:
        A sorted list of integer years, e.g. ``[2007, 2008, 2009]``.
    """

    return get_available_years_for_company(symbol)


@_make_tool
def get_average_repurchase_price_tool(symbol: str, year: int) -> float:
    """Average price paid per share (USD) for *symbol* in *year*.

    Args:
        symbol: Company ticker (e.g. ``"SLB"``).
        year:   Calendar year of interest (e.g. ``2009``).

    Returns:
        The average repurchase price expressed in U.S. dollars.
    """

    return get_average_repurchase_price(symbol, year)


@_make_tool
def compute_percentage_change_tool(start_price: float, end_price: float) -> int:
    """Compute the integer percent change from *start_price* to *end_price*.

    Args:
        start_price: Older (baseline) price.
        end_price:   Newer (comparison) price.

    Returns:
        The rounded percentage change. A negative value indicates a decrease.
    """

    return compute_percentage_change(start_price, end_price)

###############################################################################
#                💤  Supplementary / distracting tools 💤                    #
###############################################################################


@_make_tool
def list_quarterly_dividends_tool(symbol: str, year: int) -> List[float]:
    """Return the four quarterly dividend amounts for a company in a given year.

    Args:
        symbol: Company ticker symbol.
        year:   Fiscal year for which to fetch dividend data.

    Returns:
        A list containing the four dividend-per-share values.
    """

    return list_quarterly_dividends(symbol, year)


@_make_tool
def get_year_with_highest_avg_price_tool(symbol: str) -> Tuple[int, float]:
    """Return the (year, price) pair with the highest average repurchase price.

    Args:
        symbol: Company ticker symbol.

    Returns:
        A tuple ``(year, price)`` where *price* is the maximum average
        repurchase price observed for the company.
    """

    return get_year_with_highest_avg_price(symbol)

###############################################################################
#                            📦  Tool registry 📦                             #
###############################################################################

TOOLS = [
    list_all_company_symbols_tool,
    get_company_name_tool,
    get_available_years_for_company_tool,
    get_average_repurchase_price_tool,
    compute_percentage_change_tool,
    # –– extras (potential distractions) ––
    list_quarterly_dividends_tool,
    get_year_with_highest_avg_price_tool,
]
