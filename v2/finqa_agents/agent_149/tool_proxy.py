from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *smolagents*-compatible tool wrappers that the agent_runner.py
script expects.  Every public helper defined in *tools_augmented.py* is
wrapped with the @_make_tool decorator so the LLM can invoke it at run-time.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the **raw** helper functions that actually hit the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_investment_names,
    get_ticker_for_investment,
    get_price_for_ticker_on_date,
    calculate_percentage_return,
    get_investments_by_category,
    search_investments,
    get_average_dividend,
)

# ---------------------------------------------------------------------------
# Minimal wrappers – just enough to satisfy *smolagents*’ interface
# ---------------------------------------------------------------------------


@_make_tool
def list_all_investment_names_tool() -> List[str]:
    """Return every investment name stored in the synthetic DB.

    Args:
    Returns:
        A list of investment names sorted alphabetically.
    """

    return list_all_investment_names()


@_make_tool
def get_ticker_for_investment_tool(investment_name: str) -> str:
    """Translate the official *investment name* to its ticker symbol.

    Args:
        investment_name: Exact name as stored in the DB (e.g. "Humana Inc.").
    Returns:
        The corresponding ticker (e.g. "HUM").
    """

    return get_ticker_for_investment(investment_name)


@_make_tool
def get_price_for_ticker_on_date_tool(ticker: str, date: str) -> float:
    """Return the closing price for *ticker* on *date* (YYYY-MM-DD).

    Args:
        ticker: Equity / index ticker (e.g. "HUM").
        date:   Calendar date in ISO format, e.g. "2010-12-31".
    Returns:
        The recorded closing price.
    """

    return get_price_for_ticker_on_date(ticker, date)


@_make_tool
def calculate_percentage_return_tool(start_price: float, end_price: float) -> float:
    """Compute the simple percentage change between two prices.

    Args:
        start_price: Price at the beginning of the window.
        end_price:   Price at the end of the window.
    Returns:
        Percentage change as a *float* (e.g. 62.0 for 62 %).
    """

    return calculate_percentage_return(start_price, end_price)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required for the optimal reasoning)
# ---------------------------------------------------------------------------


@_make_tool
def get_investments_by_category_tool(category: str) -> List[str]:
    """List investments belonging to *category* (case-insensitive).

    Args:
        category: Category name such as "Healthcare Provider".
    Returns:
        Matching investment names sorted alphabetically.
    """

    return get_investments_by_category(category)


@_make_tool
def search_investments_tool(keyword: str) -> List[str]:
    """Fuzzy-search investments whose *name* or ticker contains *keyword*.

    Args:
        keyword: Sub-string to match.
    Returns:
        List of matching investment names.
    """

    return search_investments(keyword)


@_make_tool
def get_average_dividend_tool(investment_name: str, start_date: str, end_date: str) -> float:
    """Return the average cash dividend paid between two dates.

    Args:
        investment_name: Official investment name.
        start_date:      Start date in ISO format (YYYY-MM-DD).
        end_date:        End date in ISO format (YYYY-MM-DD).
    Returns:
        Average dividend amount (float).
    """

    return get_average_dividend(investment_name, start_date, end_date)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_investment_names_tool,
    get_ticker_for_investment_tool,
    get_price_for_ticker_on_date_tool,
    calculate_percentage_return_tool,
    # Supplementary tools
    get_investments_by_category_tool,
    search_investments_tool,
    get_average_dividend_tool,
]
