from __future__ import annotations

"""tool_proxy.py
This module exposes the *tools* that a smolagents `ToolCallingAgent` may use.
Each public function in `tools_augmented.py` that is relevant to the scenario
gets a thin wrapper decorated with `@_make_tool`.  A list named **TOOLS** –
required by `agent_runner.py` – collects all wrapped callables.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers imported from our synthetic-finance toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_symbol_for_series,
    get_symbol_for_index,
    get_security_id,
    get_closing_price,
    list_prices_between,
    calculate_simple_return,
    get_dividend,
    list_all_securities_by_type,
)

###############################################################################
# Wrapper functions (type-annotated & documented) – one per underlying helper
###############################################################################

@_make_tool
def get_symbol_for_series_tool(series_name: str) -> Optional[str]:
    """Translate a share-class description such as "series c" into its ticker.

    Args:
        series_name: Human-readable share-class descriptor (e.g. ``"series c"``).
    Returns:
        Corresponding ticker symbol (e.g. ``"DISCK"``) or *None* if unknown.
    """

    return get_symbol_for_series(series_name)


@_make_tool
def get_symbol_for_index_tool(index_name: str) -> Optional[str]:
    """Translate an equity-index name such as "S&P 500" into its internal symbol.

    Args:
        index_name: Human-readable index name.
    Returns:
        Internal ticker symbol (e.g. ``"SP500"``) or *None* if not found.
    """

    return get_symbol_for_index(index_name)


@_make_tool
def get_security_id_tool(symbol: str) -> Optional[int]:
    """Convert a ticker *symbol* into the primary-key *security_id*.

    Args:
        symbol: Ticker symbol (e.g. ``"DISCK"``).
    Returns:
        Integer security_id or *None* when the symbol is absent from the DB.
    """

    return get_security_id(symbol)


@_make_tool
def get_closing_price_tool(security_id: int, trade_date: str) -> Optional[float]:
    """Retrieve the closing price for *security_id* on *trade_date*.

    Args:
        security_id: Primary-key identifier.
        trade_date:  Trade date in ISO format ``YYYY-MM-DD``.
    Returns:
        Closing price or *None* if no record exists.
    """

    return get_closing_price(security_id, trade_date)


@_make_tool
def list_prices_between_tool(
    security_id: int,
    start_date: str,
    end_date: str,
) -> List[Tuple[str, float]]:
    """Return all (date, close_price) tuples between *start_date* and *end_date*.

    Args:
        security_id: Primary-key identifier.
        start_date:  Inclusive start date ``YYYY-MM-DD``.
        end_date:    Inclusive end date ``YYYY-MM-DD``.
    Returns:
        List of tuples ``[(date, price), …]`` ordered by date ascending.
    """

    return list_prices_between(security_id, start_date, end_date)


@_make_tool
def calculate_simple_return_tool(
    security_id: int,
    start_date: str,
    end_date: str,
) -> Optional[float]:
    """Calculate the simple percentage return between two dates.

    Args:
        security_id: Primary-key identifier.
        start_date:  Inclusive start date ``YYYY-MM-DD``.
        end_date:    Inclusive end date ``YYYY-MM-DD``.
    Returns:
        Simple return as a decimal fraction (e.g. ``0.25`` for +25 %) or *None*
        if either price is missing.
    """

    return calculate_simple_return(security_id, start_date, end_date)


@_make_tool
def get_dividend_tool(security_id: int, ex_date: str) -> Optional[float]:
    """Return the cash dividend per share for *security_id* on *ex_date*.

    Args:
        security_id: Primary-key identifier.
        ex_date:     Ex-dividend date ``YYYY-MM-DD``.
    Returns:
        Dividend amount in USD or *None* if none declared on that date.
    """

    return get_dividend(security_id, ex_date)


@_make_tool
def list_all_securities_by_type_tool(sec_type: str) -> List[str]:
    """List all ticker symbols whose *type* column matches ``sec_type``.

    Args:
        sec_type: Security type (e.g. ``"STOCK"``, ``"INDEX"``).
    Returns:
        Alphabetically sorted list of matching ticker symbols.
    """

    return list_all_securities_by_type(sec_type)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_symbol_for_series_tool,
    get_symbol_for_index_tool,
    get_security_id_tool,
    get_closing_price_tool,
    list_prices_between_tool,
    calculate_simple_return_tool,
    get_dividend_tool,
    list_all_securities_by_type_tool,
]
