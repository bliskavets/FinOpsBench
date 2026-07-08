from __future__ import annotations

"""tool_proxy.py – thin wrappers that expose the augmented tool-kit
functions to *smolagents* via the @_make_tool decorator.

The agent_runner.py script simply does:

    from tool_proxy import TOOLS

and then passes *TOOLS* to the ToolCallingAgent.  Therefore this file only
needs to:

1. Import the *real* helpers from tools_augmented.py;
2. Wrap each helper with the @_make_tool decorator so that smolagents can
   auto-generate JSON-schema definitions for OpenAI’s tool-calling API;
3. Publish the wrapper callables inside the TOOLS list (order is arbitrary
   but we mimic a logical grouping).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_market_names as _list_market_names,
    get_market_id as _get_market_id,
    list_available_metrics as _list_available_metrics,
    get_target_metric_name as _get_target_metric_name,
    get_supply_value as _get_supply_value,
    calculate_percentage as _calculate_percentage,
    round_to_whole as _round_to_whole,
    get_average_cabin_size_sqft as _get_average_cabin_size_sqft,
    get_total_passengers as _get_total_passengers,
)

###############################################################################
# Primary tools – absolutely required to solve the task
###############################################################################

@_make_tool
def list_market_names() -> List[str]:
    """Return the list of geographic market names tracked in the database.

    Returns:
        List[str]: e.g. ["asia", "europe", "global", ...].
    """
    return _list_market_names()


@_make_tool
def get_market_id(market_name: str) -> int:
    """Translate *market_name* (e.g. "global") into its internal numeric id.

    Args:
        market_name (str): Human-readable market name.
    Returns:
        int: The corresponding market_id.
    """
    return _get_market_id(market_name)


@_make_tool
def list_available_metrics() -> List[str]:
    """Return every distinct *metric* label present in the fact table.

    Returns:
        List[str]: Metric labels such as ["TARGET", "total_passengers", ...].
    """
    return _list_available_metrics()


@_make_tool
def get_target_metric_name() -> str:
    """Return the canonical metric label for weighted-average berth supply.

    Returns:
        str: The literal string identifying the target metric ("TARGET").
    """
    return _get_target_metric_name()


@_make_tool
def get_supply_value(year: int, market_id: int, metric: str) -> int:
    """Fetch the *supply* value for a given (year, market_id, metric) triple.

    Args:
        year (int): Fiscal year, e.g. 2005.
        market_id (int): Internal identifier of the cruise market.
        metric (str): Metric label (usually what get_target_metric_name() returns).
    Returns:
        int: The stored berth-supply value.
    """
    return _get_supply_value(year, market_id, metric)


@_make_tool
def calculate_percentage(part: float, whole: float) -> float:
    """Compute *part* expressed as a percentage of *whole* (unrounded).

    Args:
        part (float): Numerator.
        whole (float): Denominator (must not be zero).
    Returns:
        float: Raw percentage value.
    """
    return _calculate_percentage(part, whole)


@_make_tool
def round_to_whole(number: float) -> int:
    """Round *number* to the nearest integer (banker’s rounding).

    Args:
        number (float): Value to round.
    Returns:
        int: Rounded integer.
    """
    return _round_to_whole(number)

###############################################################################
# Distraction tools – unnecessary for the optimal solution but exported to
# mirror the full environment and increase agent search space.
###############################################################################

@_make_tool
def get_average_cabin_size_sqft(year: int, market_name: str) -> int:
    """Return the average cabin size in square feet (red herring).

    Args:
        year (int): Fiscal year.
        market_name (str): Market name.
    Returns:
        int: Pseudo-random square-foot figure.
    """
    return _get_average_cabin_size_sqft(year, market_name)


@_make_tool
def get_total_passengers(year: int, market_name: str) -> int:
    """Return the total passengers carried (another red herring).

    Args:
        year (int): Fiscal year.
        market_name (str): Market name.
    Returns:
        int: Pseudo-random passenger count.
    """
    return _get_total_passengers(year, market_name)


###############################################################################
# Public export consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_market_names,
    get_market_id,
    list_available_metrics,
    get_target_metric_name,
    get_supply_value,
    calculate_percentage,
    round_to_whole,
    get_average_cabin_size_sqft,
    get_total_passengers,
]
