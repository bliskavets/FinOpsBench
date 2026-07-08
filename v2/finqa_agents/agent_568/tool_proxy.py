from __future__ import annotations

"""Tool–proxy module that exposes the *augmented* finance-scenario utilities
as smolagents-compatible tools.

The agent_runner.py script imports `TOOLS` from this module and passes the
wrapped callables directly to `smolagents.ToolCallingAgent`.  Each wrapper is
annotated with `@_make_tool`, giving the LLM access to the schema & natural
language description required for function-calling.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw business-logic helpers implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_stock_id_by_symbol,
    fetch_cumulative_value_for_stock_id,
    calculate_percentage_return,
    # supplementary / noise helpers – still exposed to mirror full tool list
    fetch_stock_series,
    list_all_stock_symbols,
    fetch_market_index_value,
)

###############################################################################
# 🛠️  Primary tools required to solve the user’s task
###############################################################################


@_make_tool
def get_stock_internal_id(symbol: str) -> int:  # noqa: D401
    """Return the internal numeric ID for a stock ticker.

    Args:
        symbol: Stock ticker such as "DISCB" (case-insensitive).

    Returns:
        Integer ID used internally by the database; required for downstream
        queries that operate on IDs instead of symbols.
    """
    return fetch_stock_id_by_symbol(symbol)


@_make_tool
def get_stock_cumulative_value(stock_id: int, price_date: str) -> float:  # noqa: D401
    """Return the cumulative TSR value for a stock on a specific date.

    Args:
        stock_id: Numeric ID obtained via :pyfunc:`get_stock_internal_id`.
        price_date: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        Cumulative value where 100.00 represents the initial $100 investment.
    """
    return fetch_cumulative_value_for_stock_id(stock_id, price_date)


@_make_tool
def compute_percentage_return(start_value: float, end_value: float) -> float:  # noqa: D401
    """Compute the percentage change between two values (rounded to 2 dp).

    Formula: `(end_value − start_value) / start_value × 100`.

    Args:
        start_value: Numerical value at the *start* date (must be non-zero).
        end_value: Numerical value at the *end* date.

    Returns:
        Percentage change rounded to two decimals.  Positive indicates gain;
        negative indicates loss.
    """
    return calculate_percentage_return(start_value, end_value)

###############################################################################
# 🌀  Supplementary / distraction tools (not needed for optimal answer)
###############################################################################


@_make_tool
def get_stock_series(symbol: str) -> Optional[str]:  # noqa: D401
    """Return the share-series descriptor for a given stock symbol.

    Args:
        symbol: Stock ticker (e.g., "DISCB").

    Returns:
        Human-readable series label such as "Series B", or *None* if absent.
    """
    return fetch_stock_series(symbol)


@_make_tool
def list_all_stocks() -> List[str]:  # noqa: D401
    """List every stock ticker stored in the database (alphabetical)."""
    return list_all_stock_symbols()


@_make_tool
def get_market_index_value(index_name: str, price_date: str) -> float:  # noqa: D401
    """Return the cumulative value for a market index on a given date.

    Args:
        index_name: Name of the index (e.g., "S&P 500").
        price_date: ISO date string (YYYY-MM-DD).
    """
    return fetch_market_index_value(index_name, price_date)

###############################################################################
# 📜  Registry expected by agent_runner.py
###############################################################################

TOOLS = [
    get_stock_internal_id,
    get_stock_cumulative_value,
    compute_percentage_return,
    # supplementary helpers
    get_stock_series,
    list_all_stocks,
    get_market_index_value,
]
