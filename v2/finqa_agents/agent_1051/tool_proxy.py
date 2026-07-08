from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module exposes the *exact* same high-level helper functions defined in
``tools_augmented.py`` to a `smolagents` ToolCallingAgent.  Each helper is
wrapped with the ``@tool`` decorator so the LLM can discover and invoke it via
function-calling.

Only very thin wrappers are created—no extra logic is added—so the behaviour
is guaranteed to stay identical to the canonical helpers.
"""

from typing import List

from tools_augmented import (
    lookup_ticker_by_company_name,
    get_last_trading_day_of_year,
    get_price_on,
    get_year_end_price,
    calculate_roi,
    list_companies_in_sector,
    get_total_dividends,
)

# ---------------------------------------------------------------------------
# Import the decorator.  If *smolagents* is absent (e.g. in static analysis
# environments) we create a no-op fallback so the import still succeeds.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – safety net only
    def _make_tool(fn):  # type: ignore
        """Fallback decorator that returns the function unchanged."""
        return fn


# ---------------------------------------------------------------------------
# Tool wrappers (docstrings must enumerate arguments for smolagents parser)
# ---------------------------------------------------------------------------

@_make_tool
def lookup_ticker_by_company_name_tool(company_name: str) -> str:
    """Resolve the primary trading ticker for a company.

    Args:
        company_name: Exact, case-sensitive legal name of the company.

    Returns:
        Corresponding ticker symbol (e.g., "UPS").
    """
    return lookup_ticker_by_company_name(company_name)


@_make_tool
def get_last_trading_day_of_year_tool(year: int) -> str:
    """Return the ISO date of the final recorded trading day in *year*.

    Args:
        year: Four-digit calendar year.

    Returns:
        ISO formatted date string (YYYY-MM-DD).
    """
    return get_last_trading_day_of_year(year)


@_make_tool
def get_price_on_tool(date: str, ticker: str) -> float:
    """Return the closing price for *ticker* on a specific *date*.

    Args:
        date: ISO date string (YYYY-MM-DD).
        ticker: Trading ticker symbol.

    Returns:
        Closing price expressed in USD.
    """
    return get_price_on(date, ticker)


@_make_tool
def get_year_end_price_tool(ticker: str, year: int) -> float:
    """Convenience wrapper that fetches the price on the last trading day of *year*.

    Args:
        ticker: Trading ticker symbol.
        year: Four-digit calendar year.

    Returns:
        Closing price on the final trading day of *year*.
    """
    return get_year_end_price(ticker, year)


@_make_tool
def calculate_roi_tool(purchase_price: float, sale_price: float, decimals: int = 1) -> str:
    """Compute the percent return on investment between two price points.

    Args:
        purchase_price: Entry price.
        sale_price: Exit price.
        decimals: Number of decimal places in the formatted percentage.

    Returns:
        ROI string formatted like "-8.9%".
    """
    return calculate_roi(purchase_price, sale_price, decimals)


@_make_tool
def list_companies_in_sector_tool(sector_name: str) -> List[str]:
    """List the ticker symbols that belong to a given sector (distractor).

    Args:
        sector_name: Sector name, e.g. "Industrials".

    Returns:
        Sorted list of ticker symbols in that sector.
    """
    return list_companies_in_sector(sector_name)


@_make_tool
def get_total_dividends_tool(ticker: str, start_year: int, end_year: int) -> float:
    """Return cumulative dividends paid by *ticker* between two years (inclusive).

    Args:
        ticker: Trading ticker symbol.
        start_year: First year in the range.
        end_year: Last year in the range.

    Returns:
        Total dividends (USD) rounded to two decimals.
    """
    return get_total_dividends(ticker, start_year, end_year)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    lookup_ticker_by_company_name_tool,
    get_last_trading_day_of_year_tool,
    get_price_on_tool,
    get_year_end_price_tool,
    calculate_roi_tool,
    list_companies_in_sector_tool,
    get_total_dividends_tool,
]
