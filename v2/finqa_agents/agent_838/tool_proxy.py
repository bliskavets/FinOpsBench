from __future__ import annotations

"""tool_proxy.py
Expose the augmented-finance helpers as *smolagents* tools so that
`agent_runner.py` can import a ready-made TOOLS list.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

# Domain helpers implemented in tools_augmented.py --------------------------
from tools_augmented import (
    lookup_asset_id,
    list_dates_for_asset_id,
    get_cumulative_return_value,
    calculate_percentage_growth,
    list_assets_by_type,
    sample_random_returns_for_asset,
)

###############################################################################
# Core tools – required to solve the target question                         #
###############################################################################

@_make_tool
def lookup_asset_id_tool(symbol: str) -> int:
    """Translate a public ticker symbol (e.g. "CITI") into the internal asset_id.

    Args:
        symbol: Public ticker symbol.
    Returns:
        Internal numeric id used in the synthetic DB.
    """
    return lookup_asset_id(symbol)


@_make_tool
def list_dates_for_asset_id_tool(asset_id: int) -> List[str]:
    """Return all observation dates for the specified asset, sorted chronologically.

    Args:
        asset_id: Numeric identifier returned by ``lookup_asset_id``.
    Returns:
        A list of date strings (ISO-ish format like ``31-dec-2010``).
    """
    return list_dates_for_asset_id(asset_id)


@_make_tool
def get_cumulative_return_value_tool(asset_id: int, date: str) -> float:
    """Fetch the cumulative total-return value for ``asset_id`` on ``date``.

    Args:
        asset_id: Internal id.
        date: Date string exactly matching a row in the DB.
    Returns:
        Numeric total-return figure.
    """
    return get_cumulative_return_value(asset_id, date)


@_make_tool
def calculate_percentage_growth_tool(start_value: float, end_value: float, precision: int = 2) -> str:
    """Compute percentage growth from ``start_value`` to ``end_value``.

    Args:
        start_value: Initial numeric value.
        end_value: Final numeric value.
        precision: Number of decimal places to include (default 2).
    Returns:
        Formatted percentage string, e.g. "10.14%".
    """
    return calculate_percentage_growth(start_value, end_value, precision)

###############################################################################
# Supplementary / distraction tools – not needed for optimal plan            #
###############################################################################

@_make_tool
def list_assets_by_type_tool(asset_type: str) -> List[str]:
    """List all ticker symbols that belong to the supplied ``asset_type``.

    Args:
        asset_type: One of "EQUITY", "INDEX", "COMMODITY", …
    Returns:
        Sorted list of ticker symbols.
    """
    return list_assets_by_type(asset_type)


@_make_tool
def sample_random_returns_for_asset_tool(symbol: str, n: int = 3) -> List[dict]:
    """Return up to ``n`` random (date, value) pairs for the requested asset.

    Args:
        symbol: Ticker symbol (case-insensitive).
        n: Number of samples to return (default 3).
    Returns:
        A list of dictionaries, each with keys ``date`` and ``return``.
    """
    return sample_random_returns_for_asset(symbol, n)

###############################################################################
# Public list consumed by agent_runner.py                                    #
###############################################################################

TOOLS = [
    lookup_asset_id_tool,
    list_dates_for_asset_id_tool,
    get_cumulative_return_value_tool,
    calculate_percentage_growth_tool,
    list_assets_by_type_tool,
    sample_random_returns_for_asset_tool,
]
