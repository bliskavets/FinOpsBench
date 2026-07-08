from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the business-logic helpers found in
``tools_augmented.py`` as *smolagents* compatible tools.  Every public wrapper
is decorated with ``@smolagents.tools.tool`` so that the agent created in
``agent_runner.py`` can discover, validate and invoke them.

IMPORTANT:  The *smolagents* library inspects each function's *docstring* to
build a JSON schema for tool calling.  Therefore **every argument must be
explicitly documented** in an ``Args:`` section; otherwise an exception will
be raised at import time.  The docstrings below follow that convention.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_companies,
    list_dividend_types,
    list_dividend_years,
    get_dividend_amount,
    get_total_dividend_for_period,
    list_dividend_announcements,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[Dict[str, str]]:
    """Search for companies whose *name* contains a keyword.

    Args:
        keyword: Free-text fragment to look for inside company names.  The
            search is case-insensitive and supports partial matches (SQL LIKE).

    Returns:
        A list of dictionaries – each with keys ``ticker`` and ``name`` – for
        all matching companies sorted alphabetically by name.
    """

    return search_companies(keyword)


@_make_tool
def list_dividend_types_tool(ticker: str) -> List[str]:
    """Return the distinct dividend *types* that exist for a company.

    Args:
        ticker: Stock-ticker symbol (e.g. ``"RSG"``).  Comparison is
            case-insensitive.

    Returns:
        Alphabetically-sorted list of dividend types such as ``"cash"``,
        ``"stock"`` or ``"special"``.  If the ticker is unknown the list is
        empty.
    """

    return list_dividend_types(ticker)


@_make_tool
def list_dividend_years_tool(ticker: str, dividend_type: str = "cash") -> List[int]:
    """List fiscal years that contain a given dividend *type* for a company.

    Args:
        ticker: Stock-ticker symbol (case-insensitive).
        dividend_type: The dividend flavour to filter on.  Defaults to
            ``"cash"``.

    Returns:
        Ascending list of fiscal-year integers.  Returns an empty list if no
        matching rows are found.
    """

    return list_dividend_years(ticker, dividend_type)


@_make_tool
def get_dividend_amount_tool(
    ticker: str,
    year: int,
    dividend_type: str = "cash",
) -> Optional[float]:
    """Fetch one dividend amount from the database.

    Args:
        ticker: Stock-ticker symbol.
        year: Fiscal year of interest (e.g. ``2018``).
        dividend_type: Dividend flavour (default ``"cash"``).

    Returns:
        The dividend amount *in millions USD* if found, otherwise ``None``.
    """

    return get_dividend_amount(ticker, year, dividend_type)


@_make_tool
def get_total_dividend_for_period_tool(
    ticker: str,
    start_year: int,
    end_year: int,
    dividend_type: str = "cash",
) -> float:
    """Aggregate dividend amounts for a contiguous period.

    Args:
        ticker: Stock-ticker symbol.
        start_year: First year (inclusive).
        end_year: Last year (inclusive).
        dividend_type: Dividend flavour to aggregate (default ``"cash"``).

    Returns:
        Total dividend amount – in millions USD – over the specified interval.
        If no rows match, returns ``0.0``.
    """

    return get_total_dividend_for_period(ticker, start_year, end_year, dividend_type)


@_make_tool
def list_dividend_announcements_tool(ticker: str) -> List[Dict[str, Any]]:
    """Retrieve per-share dividend announcements (distractor tool).

    Args:
        ticker: Stock-ticker symbol.

    Returns:
        Chronologically-sorted list of dictionaries with keys
        ``announcement_date`` (ISO string) and ``dividend_per_share``.  Returns
        an empty list if the ticker has no announcements.
    """

    return list_dividend_announcements(ticker)


###############################################################################
#                               Public export                                 #
###############################################################################

TOOLS = [
    search_companies_tool,
    list_dividend_types_tool,
    list_dividend_years_tool,
    get_dividend_amount_tool,
    get_total_dividend_for_period_tool,
    list_dividend_announcements_tool,  # included for completeness / noise
]
