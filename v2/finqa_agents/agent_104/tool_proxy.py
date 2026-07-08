from __future__ import annotations

"""tool_proxy.py
------------------
This module exposes the callable tools that the LLM agent can invoke via the
*smolagents* tool-calling protocol.  Each public helper function from
``tools_augmented.py`` is wrapped with the ``@smolagents.tools.tool``
decorator so that the agent runner can discover their JSON schemas
automatically.

The list named ``TOOLS`` is imported by ``agent_runner.py`` and therefore must
contain **all** tool callables that should be available to the agent.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_index_id_by_name,
    get_index_value_by_id,
    calculate_return_percentage,
    calculate_profit_from_investment,
    round_to_nearest_ten_thousand,
    list_market_indexes_in_region,
    get_full_time_series,
    sample_random_trades,
)

###############################################################################
# Core tools – required for the optimal reasoning path
###############################################################################


@_make_tool
def find_index_id_by_name_tool(index_name: str) -> int:  # noqa: D401
    """Return the internal numeric identifier for a market index.

    Args:
        index_name: Exact name of the market index (e.g. "NASDAQ Composite").

    Returns:
        An integer primary-key identifying the requested index within the
        SQLite database.
    """

    return find_index_id_by_name(index_name)


@_make_tool
def get_index_value_by_id_tool(index_id: int, date: str) -> float:  # noqa: D401
    """Fetch the indexed level (base 100 on 2009-01-03) for *index_id* at *date*.

    Args:
        index_id: Identifier obtained via ``find_index_id_by_name_tool``.
        date: ISO-formatted date string (``YYYY-MM-DD``).

    Returns:
        The market-index level (float) recorded for the supplied date.
    """

    return get_index_value_by_id(index_id, date)


@_make_tool
def calculate_return_percentage_tool(initial_value: float, final_value: float) -> float:  # noqa: D401
    """Compute the cumulative return between two index levels.

    Args:
        initial_value: Index level at the start date.
        final_value: Index level at the end date.

    Returns:
        Return expressed as a decimal fraction (e.g. ``0.25`` for +25 %).
    """

    return calculate_return_percentage(initial_value, final_value)


@_make_tool
def calculate_profit_from_investment_tool(principal: float, return_percentage: float) -> float:  # noqa: D401
    """Translate a return percentage into dollar profit or loss.

    Args:
        principal: Dollar amount initially invested.
        return_percentage: Return as a decimal fraction (e.g. ``0.3932``).

    Returns:
        Corresponding profit (positive) or loss (negative) in USD.
    """

    return calculate_profit_from_investment(principal, return_percentage)


@_make_tool
def round_to_nearest_ten_thousand_tool(amount: float) -> int:  # noqa: D401
    """Round *amount* to the nearest $10,000 and return it as an int.

    Args:
        amount: Dollar figure to round.

    Returns:
        The rounded amount expressed as an integer.
    """

    return round_to_nearest_ten_thousand(amount)

###############################################################################
# Supplementary / distraction tools – not required for the optimal path
###############################################################################


@_make_tool
def list_market_indexes_in_region_tool(region: str) -> List[str]:  # noqa: D401
    """List the names of all market indexes belonging to *region*.

    Args:
        region: Region string stored in the database (e.g. "US").

    Returns:
        A list of index names located in the specified region.
    """

    return list_market_indexes_in_region(region)


@_make_tool
def get_full_time_series_tool(index_name: str) -> Dict[str, float]:  # noqa: D401
    """Retrieve the complete {date: value} mapping for *index_name*.

    Args:
        index_name: Exact name of the market index.

    Returns:
        Dictionary whose keys are ISO date strings and values are index levels.
    """

    return get_full_time_series(index_name)


@_make_tool
def sample_random_trades_tool(index_name: str, n: int = 3) -> List[dict]:  # noqa: D401
    """Return *n* random synthetic trade-ledger rows for *index_name*.

    Args:
        index_name: Market index whose fake trades should be sampled.
        n: Number of random rows to return (default = 3).

    Returns:
        A list of dictionaries, each containing ``trade_date``, ``quantity`` and
        ``price`` keys.  This is purely distractive information.
    """

    return sample_random_trades(index_name, n)

###############################################################################
# Public registry consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    # Core tools
    find_index_id_by_name_tool,
    get_index_value_by_id_tool,
    calculate_return_percentage_tool,
    calculate_profit_from_investment_tool,
    round_to_nearest_ten_thousand_tool,
    # Supplementary / extras
    list_market_indexes_in_region_tool,
    get_full_time_series_tool,
    sample_random_trades_tool,
]
