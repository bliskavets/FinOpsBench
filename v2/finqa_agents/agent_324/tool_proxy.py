from __future__ import annotations

"""tool_proxy.py – Adapter layer that exposes the low-level functions found in
*tools_augmented.py* as smolagents-compatible tools.

Each wrapper is decorated with ``@_make_tool`` so that *smolagents* can infer
its signature and automatically generate the JSON schema required for
function-calling LLMs.  The wrappers do **not** add any business logic – they
simply forward the call to the original implementation while providing
complete, parse-friendly docstrings (arguments and return types documented).

agent_runner.py imports a list called ``TOOLS`` from this module; therefore we
collect the wrapped callables in that list at the bottom of the file.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw domain functions to be wrapped
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_tickers,
    get_company_overview,
    get_company_id,
    get_outstanding_shares,
    get_registered_holders,
    calculate_average_shares_per_holder,
    get_closing_price_on_date,
)

###############################################################################
# Wrapper functions (1-to-1 with the raw functions)                          #
###############################################################################


@_make_tool
def list_all_tickers_tool() -> List[str]:
    """Return every ticker symbol present in the synthetic finance database.

    Args:
        None

    Returns:
        A list of ticker strings, e.g. ``["REG", "ACM", "GLX"]``.
    """

    return list_all_tickers()


@_make_tool
def get_company_overview_tool(ticker: str) -> Dict[str, str]:
    """Fetch basic identifying information for a company.

    Args:
        ticker: Stock-ticker symbol (case-insensitive), e.g. ``"REG"``.

    Returns:
        Dictionary with two keys:
            ``id``   – internal integer company identifier.
            ``name`` – full legal entity name.
    """

    return get_company_overview(ticker)


@_make_tool
def get_company_id_tool(ticker: str) -> int:
    """Translate *ticker* into the internal ``company_id`` used by other tools.

    Args:
        ticker: Stock-ticker symbol, e.g. ``"REG"``.

    Returns:
        Integer company ID.
    """

    return get_company_id(ticker)


@_make_tool
def get_outstanding_shares_tool(company_id: int, as_of_date: str) -> int:
    """Number of shares outstanding for a company on a specific date.

    Args:
        company_id: Internal numeric identifier obtained from
            ``get_company_id_tool``.
        as_of_date: Date string in ISO format ``YYYY-MM-DD`` (e.g. ``"2008-02-29"``).

    Returns:
        Integer share count.
    """

    return get_outstanding_shares(company_id, as_of_date)


@_make_tool
def get_registered_holders_tool(company_id: int, as_of_date: str) -> int:
    """Number of registered shareholders for a company on a given date.

    Args:
        company_id: Internal numeric company identifier.
        as_of_date: ISO date string ``YYYY-MM-DD``.

    Returns:
        Integer count of registered holders.
    """

    return get_registered_holders(company_id, as_of_date)


@_make_tool
def calculate_average_shares_per_holder_tool(shares: int, holders: int) -> int:
    """Compute ``shares // holders`` (floor division).

    Args:
        shares: Number of shares outstanding.
        holders: Number of registered holders.  Must be greater than zero.

    Returns:
        Integer average shares per holder (floor-divided).
    """

    return calculate_average_shares_per_holder(shares, holders)


@_make_tool
def get_closing_price_on_date_tool(ticker: str, trade_date: str) -> float:
    """Retrieve the daily closing share price – *decoy* tool, not required.

    Args:
        ticker: Stock-ticker symbol.
        trade_date: ISO date string ``YYYY-MM-DD``.

    Returns:
        Closing price as a floating-point number.
    """

    return get_closing_price_on_date(ticker, trade_date)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py                                    #
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_tickers_tool,
    get_company_overview_tool,
    get_company_id_tool,
    get_outstanding_shares_tool,
    get_registered_holders_tool,
    calculate_average_shares_per_holder_tool,
    get_closing_price_on_date_tool,
]
