"""tool_proxy.py
Expose the finance-domain helper functions contained in *tools_augmented.py*
so that they can be consumed by a HuggingFace **smolagents** `ToolCallingAgent`.

Every public helper is wrapped with the `@_make_tool` decorator, **and** each
wrapper provides a full Google-style docstring so that *smolagents* can parse
parameter descriptions and build an OpenAI-compatible JSON schema.
"""
from __future__ import annotations

from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party – supplied by the evaluation harness
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific implementation functions (imported from our augmented API)
# ---------------------------------------------------------------------------
from tools_augmented import (
    company_overview,
    list_exchanges_for_date,
    get_closing_price,
    get_holders_count,
    compute_market_value,
    average_monthly_price,
    list_all_symbols,
)

###############################################################################
# Wrapped helpers – **each** has a fully-specified docstring so that the
# smolagents schema-extraction utility is satisfied.
###############################################################################


@_make_tool
def company_overview_tool(symbol: str) -> dict:  # noqa: D401
    """Return basic metadata for a stock ticker.

    Args:
        symbol: Stock ticker symbol, e.g. ``"MKTX"``.

    Returns:
        A dictionary containing at least the keys ``id``, ``symbol`` and
        ``name`` that describe the company.
    """

    return company_overview(symbol)


@_make_tool
def list_exchanges_for_date_tool(symbol: str, date: str) -> List[str]:  # noqa: D401
    """List every exchange that recorded a price for *symbol* on *date*.

    Args:
        symbol: Stock ticker (e.g. ``"MKTX"``).
        date: Calendar date in ``YYYY-MM-DD`` format (e.g. ``"2015-02-20"``).

    Returns:
        A list of human-readable exchange names.
    """

    return list_exchanges_for_date(symbol, date)


@_make_tool
def get_closing_price_tool(symbol: str, exchange_name: str, date: str) -> float:  # noqa: D401
    """Fetch the *closing price* for a stock on a given exchange and date.

    Args:
        symbol: Stock ticker symbol (e.g. ``"MKTX"``).
        exchange_name: Exchange name exactly as stored in the DB, e.g.
            ``"NASDAQ Global Select Market"``.
        date: Trading date in ``YYYY-MM-DD`` format.

    Returns:
        The closing price as a floating-point number.
    """

    return get_closing_price(symbol, exchange_name, date)


@_make_tool
def get_holders_count_tool(symbol: str, category_description: str, date: str) -> int:  # noqa: D401
    """Return the *number of holders* for a stock on a specific date.

    Args:
        symbol: Stock ticker symbol.
        category_description: Holder category description, typically
            ``"record"`` or ``"beneficial"``.
        date: Calendar date in ``YYYY-MM-DD`` format.

    Returns:
        Integer count of holders that match the given category on the date.
    """

    return get_holders_count(symbol, category_description, date)


@_make_tool
def compute_market_value_tool(price: float, holders: int) -> str:  # noqa: D401
    """Compute *price × holders* and return a formatted dollar string.

    Args:
        price: Share price as a float (e.g. ``78.97``).
        holders: Number of holders (e.g. ``28``).

    Returns:
        A string formatted with a leading dollar sign and two decimals, e.g.
        ``"$ 2211.16"``.
    """

    return compute_market_value(price, holders)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal chain
# but included so that the available tool list exactly mirrors tools_augmented.
# ---------------------------------------------------------------------------


@_make_tool
def average_monthly_price_tool(
    symbol: str,
    year: int,
    month: int,
    exchange_name: Optional[str] = None,
) -> float:  # noqa: D401
    """Return the *average closing price* for a stock during a specific month.

    Args:
        symbol: Stock ticker symbol.
        year: Four-digit year (e.g. ``2015``).
        month: Month number from 1 to 12.
        exchange_name: Optional exchange filter. If provided, only prices from
            this exchange are considered in the average.

    Returns:
        Average closing price as a float.
    """

    return average_monthly_price(symbol, year, month, exchange_name)


@_make_tool
def list_all_symbols_tool() -> List[str]:  # noqa: D401
    """Return every ticker symbol present in the synthetic database.

    Args:
        None

    Returns:
        A list of ticker symbols sorted alphabetically.
    """

    return list_all_symbols()


###############################################################################
# Exported list – imported by *agent_runner.py*
###############################################################################

TOOLS = [
    company_overview_tool,
    list_exchanges_for_date_tool,
    get_closing_price_tool,
    get_holders_count_tool,
    compute_market_value_tool,
    average_monthly_price_tool,  # decoy
    list_all_symbols_tool,       # decoy
]
