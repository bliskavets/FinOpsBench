from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
This module exposes the high-level helper functions defined in
`tools_augmented.py` to *smolagents* by wrapping each one with the
`@_make_tool` decorator.  The wrapped callables are collected in the
`TOOLS` list, which is imported by *agent_runner.py*.

Only thin wrappers are provided – all business logic lives in the
original helpers.  Each wrapper contains a fully-specified docstring so
that *smolagents* can auto-generate a JSON schema for the function
signature.
"""

from typing import List, Optional, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_entities,
    get_entity_type,
    get_latest_date,
    get_latest_trading_date_for_year,
    get_cumulative_return,
    get_latest_cumulative_return,
    subtract,
    to_percentage_string,
)

################################################################################
# Wrapper functions – these are the *actual* tools seen by the language model
################################################################################


@_make_tool
def list_all_entities_tool(entity_type: Optional[str] = None) -> List[str]:
    """Return every entity name stored in the database.

    Args:
        entity_type: Optional filter – pass ``"company"`` or ``"index"`` to
            restrict the result to that entity type.  If *None*, all entities
            are returned.

    Returns:
        Alphabetically-sorted list of entity names.
    """

    return list_all_entities(entity_type)


@_make_tool
def get_entity_type_tool(entity_name: str) -> str:
    """Return the type (``"company"`` or ``"index"``) of *entity_name*.

    Args:
        entity_name: Exact name of the entity (case-sensitive).

    Returns:
        The string ``"company"`` or ``"index"``.
    """

    return get_entity_type(entity_name)


@_make_tool
def get_latest_date_tool() -> str:
    """Return the most recent calendar date present in the database.

    Returns:
        ISO-formatted date string (YYYY-MM-DD).
    """

    return get_latest_date()


@_make_tool
def get_latest_trading_date_for_year_tool(year: int) -> str:
    """Return the last trading day for a given calendar year.

    Args:
        year: Four-digit year (e.g. ``2015``).

    Returns:
        ISO-formatted date string representing the final trading day of *year*.
    """

    return get_latest_trading_date_for_year(year)


@_make_tool
def get_cumulative_return_tool(entity_name: str, iso_date: str) -> float:
    """Fetch the cumulative-return index value for an entity on a specific date.

    Args:
        entity_name: Exact entity name.
        iso_date: ISO date string (YYYY-MM-DD).

    Returns:
        Cumulative return index value as ``float``.
    """

    return get_cumulative_return(entity_name, iso_date)


@_make_tool
def get_latest_cumulative_return_tool(entity_name: str) -> Dict[str, float | str]:
    """Return the most recent cumulative-return observation for *entity_name*.

    Args:
        entity_name: Exact entity name.

    Returns:
        A dict with keys ``{"date": str, "value": float}``.
    """

    return get_latest_cumulative_return(entity_name)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Subtract *b* from *a* (``a − b``) and return the result.

    Args:
        a: Minuend.
        b: Subtrahend.

    Returns:
        Arithmetic difference as ``float``.
    """

    return subtract(a, b)


@_make_tool
def to_percentage_string_tool(value: float) -> str:
    """Convert *value* to a whole-number percentage string (e.g. ``"48%"``).

    Args:
        value: Numeric value to format.

    Returns:
        Percentage string with trailing percent sign.
    """

    return to_percentage_string(value)


################################################################################
# Public export expected by *agent_runner.py*
################################################################################

TOOLS = [
    list_all_entities_tool,
    get_entity_type_tool,
    get_latest_date_tool,
    get_latest_trading_date_for_year_tool,
    get_cumulative_return_tool,
    get_latest_cumulative_return_tool,
    subtract_tool,
    to_percentage_string_tool,
]