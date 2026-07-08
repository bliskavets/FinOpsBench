from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------
A *smolagents*-compatible wrapper that exposes the helper functions
in *tools_augmented.py* as JSON-schematised callable tools.

The agent_runner.py script simply does:
    from tool_proxy import TOOLS
so we must export a list named ``TOOLS`` that contains all wrapped
functions.
"""

from typing import List, Dict, Any

from tools_augmented import (
    list_trade_type_codes,
    get_trade_type_code,
    list_trade_amounts,
    sum_amounts,
    # noise / distraction helpers – included for completeness
    get_preferred_authorised_shares,
    get_daily_close_price,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools required to answer the net-purchase question                      #
###############################################################################


@_make_tool
def list_trade_type_codes_tool() -> List[Dict[str, Any]]:
    """Return every trade-type code together with its description.

    Returns:
        List[dict]: Each dictionary has keys ``type_code`` and
        ``description``.
    """

    return list_trade_type_codes()


@_make_tool
def get_trade_type_code_tool(search_term: str) -> str:
    """Find the trade-type code whose description contains *search_term*.

    Args:
        search_term: Keyword or phrase to search for (case-insensitive).

    Returns:
        The matching ``type_code`` (for example, "PUR" or "REI").
    """

    return get_trade_type_code(search_term)


@_make_tool
def list_trade_amounts_tool(year: int, type_code: str) -> List[float]:
    """Return all trade amounts (in millions) that match the criteria.

    Args:
        year: Fiscal year of interest (e.g. 2018).
        type_code: Internal trade-type code (e.g. "PUR").

    Returns:
        A list of amounts (in millions) for the matching transactions.
    """

    return list_trade_amounts(year, type_code)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of the supplied numeric list.

    Args:
        amounts: Sequence of numeric values to be summed.

    Returns:
        The total of the *amounts* list.
    """

    return sum_amounts(amounts)

###############################################################################
# Supplementary / distraction tools – not required for optimal reasoning      #
###############################################################################


@_make_tool
def get_preferred_authorised_shares_tool(year: int) -> float:
    """Return the authorised preferred shares (in millions) for a year.

    Args:
        year: Fiscal year for which to retrieve the authorised preferred
            shares (e.g. 2018).

    Returns:
        The number of authorised preferred shares, expressed in millions.
    """

    return get_preferred_authorised_shares(year)


@_make_tool
def get_daily_close_price_tool(price_date: str) -> float:
    """Return the closing share price for the specified *price_date*.

    Args:
        price_date: Date in ISO format ``YYYY-MM-DD`` (e.g. "2018-05-14").

    Returns:
        The closing share price (USD) for that date.
    """

    return get_daily_close_price(price_date)

###############################################################################
# Public export consumed by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    list_trade_type_codes_tool,
    get_trade_type_code_tool,
    list_trade_amounts_tool,
    sum_amounts_tool,
    # noise tools
    get_preferred_authorised_shares_tool,
    get_daily_close_price_tool,
]
