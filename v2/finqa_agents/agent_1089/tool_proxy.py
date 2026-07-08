from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the toolbox functions defined in *tools_augmented.py* as *smolagents*
compatible tools so that `agent_runner.py` can import and use them.

Each wrapper simply forwards the call to the underlying helper while providing
rich doc-strings that the `smolagents` library turns into JSON schemas for
function calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_action_ids as _list_action_ids,
    get_buyback_cash_billion as _get_buyback_cash_billion,
    get_buyback_shares_million as _get_buyback_shares_million,
    get_dividend_cash_billion as _get_dividend_cash_billion,
    get_dividend_per_share as _get_dividend_per_share,
    get_market_close_price as _get_market_close_price,
)

###############################################################################
# Core tools (needed to solve the target question)                            #
###############################################################################


@_make_tool
def list_action_ids_tool(year: int, action_type: str) -> List[int]:
    """Return corporate-action IDs for the specified *year* and *type*.

    Args:
        year: Fiscal year of interest (e.g. 2015).
        action_type: Type of corporate action such as "repurchase",
            "dividend", "split", etc.  Case-insensitive.

    Returns:
        A list of integer IDs corresponding to actions of the given type that
        occurred in the chosen year.  The list may be empty if no such action
        exists.
    """

    return _list_action_ids(year, action_type)


@_make_tool
def get_buyback_cash_billion_tool(action_id: int) -> float:
    """Cash component of a share-repurchase (in **billions USD**).

    Args:
        action_id: An ID obtained via :pyfunc:`list_action_ids_tool` that
            identifies a *repurchase* corporate action.

    Returns:
        Cash spent on the buy-back, expressed in billions of U.S. dollars.
    """

    return _get_buyback_cash_billion(action_id)


@_make_tool
def get_buyback_shares_million_tool(action_id: int) -> float:
    """Share count repurchased (in **millions of shares**).

    Args:
        action_id: The corporate-action ID that refers to a share repurchase.

    Returns:
        Number of shares repurchased, in millions of shares.
    """

    return _get_buyback_shares_million(action_id)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution   #
###############################################################################


@_make_tool
def get_dividend_cash_billion_tool(year: int) -> float:
    """Cash paid out as dividends during the given year (billions USD).

    Args:
        year: Fiscal year (e.g. 2016).

    Returns:
        Cash amount, in billions of U.S. dollars, used for dividends in the
        specified year.
    """

    return _get_dividend_cash_billion(year)


@_make_tool
def get_dividend_per_share_tool(year: int) -> float:
    """Dividend declared per share (USD) for the given year.

    Args:
        year: Fiscal year to query.

    Returns:
        Dividend per share in U.S. dollars.
    """

    return _get_dividend_per_share(year)


@_make_tool
def get_market_close_price_tool(trade_date: str) -> float:
    """Closing market price of the company’s stock on a specific date.

    Args:
        trade_date: Trading date in ISO format ``YYYY-MM-DD``.

    Returns:
        Closing price in U.S. dollars.
    """

    return _get_market_close_price(trade_date)

###############################################################################
# Public list of tools consumed by `agent_runner.py`                           #
###############################################################################

TOOLS = [
    list_action_ids_tool,
    get_buyback_cash_billion_tool,
    get_buyback_shares_million_tool,
    get_dividend_cash_billion_tool,
    get_dividend_per_share_tool,
    get_market_close_price_tool,
]
