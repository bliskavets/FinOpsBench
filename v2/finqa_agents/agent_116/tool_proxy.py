from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in *tools_augmented.py* as
`smolagents` compatible *tools* so that *agent_runner.py* can import them as
`TOOLS`.

The heavy lifting (SQL queries, maths, etc.) lives in *tools_augmented.py* –
here we merely wrap those call-outs with `@smolagents.tools.tool`, give each
wrapper a fully-specified Google-style docstring (required by *smolagents* for
parameter introspection), and collect the wrappers into a list named
``TOOLS``.
"""

from typing import List, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_entities,
    get_total_return_value,
    calculate_percentage_change,
    list_calendar_dates_between,
    get_economic_indicator_value,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of every entity that has *total-return* data.

    Args:
        None
    Returns:
        list[str]: A list with entity names such as ``"hum"``, ``"s&p 500"`` …
    """

    return list_all_entities()


@_make_tool
def get_total_return_value_tool(entity_name: str, valuation_date: str) -> float:
    """Fetch the *total-return value* for an entity on a given date.

    Args:
        entity_name (str): Exact entity name, e.g. ``"hum"``.
        valuation_date (str): Valuation date in ISO format ``YYYY-MM-DD``.
    Returns:
        float: The numeric total-return value for that record.
    """

    return get_total_return_value(entity_name, valuation_date)


@_make_tool
def calculate_percentage_change_tool(initial_value: float, later_value: float) -> float:
    """Compute percentage change from an initial value to a later value.

    Args:
        initial_value (float): The starting amount (denominator).
        later_value (float): The later amount (numerator).
    Returns:
        float: Percentage change. Positive → gain, negative → loss.
    """

    return calculate_percentage_change(initial_value, later_value)


@_make_tool
def list_calendar_dates_between_tool(start_date: str, end_date: str) -> List[str]:
    """List stored calendar dates within the supplied interval (inclusive).

    Args:
        start_date (str): Start date in ISO format ``YYYY-MM-DD``.
        end_date (str): End date in ISO format ``YYYY-MM-DD``.
    Returns:
        list[str]: All calendar dates between *start_date* and *end_date*.
    """

    return list_calendar_dates_between(start_date, end_date)


@_make_tool
def get_economic_indicator_value_tool(indicator: str, date: str) -> float:
    """Return a macro-economic indicator value (mainly a distraction).

    Args:
        indicator (str): Name of the indicator, e.g. ``"cpi"``.
        date (str): ISO date ``YYYY-MM-DD`` for which to fetch the value.
    Returns:
        float: The indicator value on that date.
    """

    return get_economic_indicator_value(indicator, date)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS: List[Any] = [
    list_all_entities_tool,
    get_total_return_value_tool,
    calculate_percentage_change_tool,
    list_calendar_dates_between_tool,
    get_economic_indicator_value_tool,
]
