"""tool_proxy.py
~~~~~~~~~~~~~~~~~~

A thin *adapter* layer that exposes the domain-specific helper functions
implemented in ``tools_augmented.py`` as *smolagents* compatible tools.

Each public helper is wrapped with the ``@_make_tool`` decorator so the agent
can call it via the OpenAI function-calling interface.  The wrappers keep the
original signatures but add detailed doc-strings so that *smolagents* can auto
-generate the JSON schema that accompanies every tool.
"""
from __future__ import annotations

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw domain helpers that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_name,
    get_company_sector,
    get_quarterly_dividends,
    calculate_total_dividends,
    calculate_percentage_change,
    format_as_percentage,
    get_stock_split_history,
    get_average_quarterly_dividend,
)

###############################################################################
#                             Tool wrappers                                   #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list of all ticker symbols.

    Returns:
        List[str]: Array like ``["BA", "LMT", "NOC"]``.
    """

    return list_all_companies()


@_make_tool
def get_company_name_tool(symbol: str) -> str:
    """Resolve *symbol* to the full legal company name.

    Args:
        symbol (str): Stock-ticker symbol, e.g. ``"LMT"``.

    Returns:
        str: Company name such as "Lockheed Martin Corporation".
    """

    return get_company_name(symbol)


@_make_tool
def get_company_sector_tool(symbol: str) -> str:
    """Return the sector / industry classification for *symbol*.

    Args:
        symbol (str): Stock-ticker symbol, e.g. ``"BA"``.

    Returns:
        str: Sector name like "Aerospace & Defense".
    """

    return get_company_sector(symbol)


@_make_tool
def get_quarterly_dividends_tool(symbol: str, year: int) -> List[float]:
    """Fetch the per-share dividend paid in each quarter of *year*.

    Args:
        symbol (str): Stock-ticker symbol, e.g. ``"LMT"``.
        year (int): Fiscal year, e.g. 2018.

    Returns:
        List[float]: List ordered Q1→Q4, for example ``[2.0, 2.0, 2.0, 2.2]``.
    """

    return get_quarterly_dividends(symbol, year)


@_make_tool
def calculate_total_dividends_tool(values: List[float]) -> float:
    """Aggregate quarterly dividends into a yearly total.

    Args:
        values (List[float]): Sequence of dividend values.

    Returns:
        float: Year-total dividend per share.
    """

    return calculate_total_dividends(values)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float, decimals: int = 1) -> float:
    """Compute the percentage change from *old_value* → *new_value*.

    Args:
        new_value (float): The later / updated figure.
        old_value (float): Baseline figure to compare against.
        decimals (int, optional): Number of decimal places to round to. Defaults to 1.

    Returns:
        float: Percentage change rounded to *decimals* places.
    """

    return calculate_percentage_change(new_value, old_value, decimals)


@_make_tool
def format_as_percentage_tool(value: float, trailing_symbol: bool = True) -> str:
    """Format *value* as a human-readable percentage string.

    Args:
        value (float): Numeric percentage, e.g. ``9.9``.
        trailing_symbol (bool, optional): When ``True`` append the ``%`` sign. Defaults to ``True``.

    Returns:
        str: Formatted percentage string, e.g. ``"9.9%"``.
    """

    return format_as_percentage(value, trailing_symbol)


###############################################################################
#                   Distractor / non-essential tool wrappers                  #
###############################################################################


@_make_tool
def get_stock_split_history_tool(symbol: str) -> List[Tuple[str, str]]:
    """Return the stock-split history for *symbol* (may be empty).

    Args:
        symbol (str): Ticker symbol to query, e.g. ``"LMT"``.

    Returns:
        List[Tuple[str, str]]: Each tuple is ``(split_date, split_ratio)``.
    """

    return get_stock_split_history(symbol)


@_make_tool
def get_average_quarterly_dividend_tool(symbol: str, year: int) -> float:
    """Compute the average quarterly dividend for *symbol* in *year*.

    Args:
        symbol (str): Stock-ticker symbol.
        year (int): Fiscal year.

    Returns:
        float: Average quarterly dividend per share.
    """

    return get_average_quarterly_dividend(symbol, year)


###############################################################################
#                       Collection exported for the runner                    #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_company_name_tool,
    get_company_sector_tool,
    get_quarterly_dividends_tool,
    calculate_total_dividends_tool,
    calculate_percentage_change_tool,
    format_as_percentage_tool,
    get_stock_split_history_tool,
    get_average_quarterly_dividend_tool,
]
