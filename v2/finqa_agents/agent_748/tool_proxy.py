from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin **adapter layer** that exposes every helper from ``tools_augmented.py``
as a *smolagents* tool.  The wrappers add JSON-schema-friendly docstrings so
that HuggingFace’s **smolagents** library can automatically build the
request/response schema that underpins the Tool Calling protocol.

Only this file is imported by ``agent_runner.py``.  The actual business logic
lives in *tools_augmented.py*; we simply re-export it through the
``@_make_tool`` decorator under distinct ``*_tool`` symbols and bundle the
resulting callables in the TOOLS list expected by the runner.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_company_tickers,
    get_company_id_by_ticker,
    get_quarter_id,
    get_price_stat,
    get_trading_day_id,
    get_trading_day_price,
    quarter_name_to_number,
    percentage_change,
    get_random_daily_close,
)

###############################################################################
# 1. Wrappers – each function from tools_augmented.py becomes a smolagent tool
###############################################################################


@_make_tool
def list_company_tickers_tool() -> List[str]:
    """Return all ticker symbols present in the synthetic finance database.

    Returns:
        List[str]: Sorted list of ticker symbols, e.g. ["BAR", "BAZ", "REG"].
    """

    return list_company_tickers()


@_make_tool
def get_company_id_by_ticker_tool(ticker: str) -> int:
    """Map a ticker symbol (e.g. "REG") to its internal company identifier.

    Args:
        ticker (str): Case-insensitive company ticker.

    Returns:
        int: Primary-key of the corresponding company row.
    """

    return get_company_id_by_ticker(ticker)


@_make_tool
def get_quarter_id_tool(company_id: int, fiscal_year: int, quarter_no: int) -> int:
    """Return the quarter row id for *company_id*, *fiscal_year*, *quarter_no*.

    Args:
        company_id (int): Result of ``get_company_id_by_ticker_tool``.
        fiscal_year (int): Four-digit fiscal year (e.g. 2004).
        quarter_no (int): Quarter number (1-4).

    Returns:
        int: Row id inside the *quarter* table.
    """

    return get_quarter_id(company_id, fiscal_year, quarter_no)


@_make_tool
def get_price_stat_tool(quarter_id: int, stat_type: str) -> float:
    """Fetch a price statistic ("high", "low", etc.) for the specified quarter.

    Args:
        quarter_id (int): Identifier obtained from ``get_quarter_id_tool``.
        stat_type (str): Statistic to retrieve (case-insensitive).

    Returns:
        float: Price value corresponding to *stat_type*.
    """

    return get_price_stat(quarter_id, stat_type)


@_make_tool
def get_trading_day_id_tool(company_id: int, trade_date: str) -> int:
    """Return the trading-day row id for a company on a given ISO date.

    Args:
        company_id (int): Internal company identifier.
        trade_date (str): Date in YYYY-MM-DD format.

    Returns:
        int: Row id from the *trading_day* table.
    """

    return get_trading_day_id(company_id, trade_date)


@_make_tool
def get_trading_day_price_tool(trading_day_id: int, price_type: str) -> float:
    """Retrieve a specific price (open/close/high/low) for a trading day.

    Args:
        trading_day_id (int): Identifier from ``get_trading_day_id_tool``.
        price_type (str): Which price to fetch – "open", "close", "high", or "low".

    Returns:
        float: Requested price value.
    """

    return get_trading_day_price(trading_day_id, price_type)


@_make_tool
def quarter_name_to_number_tool(name: str) -> int:
    """Convert human-readable quarter labels to their numeric representation.

    Args:
        name (str): Examples – "Q4", "quarter ended June 30", "third".

    Returns:
        int: Integer 1-4 corresponding to the quarter.
    """

    return quarter_name_to_number(name)


@_make_tool
def percentage_change_tool(start_price: float, end_price: float) -> float:
    """Compute percentage change from *start_price* to *end_price*.

    Args:
        start_price (float): Initial price.
        end_price (float): Final price.

    Returns:
        float: Percent change rounded to one decimal place.
    """

    return percentage_change(start_price, end_price)


# Distractor / noise tool – not essential for the optimal plan
@_make_tool
def get_random_daily_close_tool(company_ticker: str) -> float:
    """Return a random 2005 closing price for the specified ticker.

    Args:
        company_ticker (str): Ticker symbol, e.g. "BAR".

    Returns:
        float: Randomly selected closing price.
    """

    return get_random_daily_close(company_ticker)


###############################################################################
# 2. Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_company_tickers_tool,
    get_company_id_by_ticker_tool,
    get_quarter_id_tool,
    get_price_stat_tool,
    get_trading_day_id_tool,
    get_trading_day_price_tool,
    quarter_name_to_number_tool,
    percentage_change_tool,
    get_random_daily_close_tool,  # distractor – still exposed
]
