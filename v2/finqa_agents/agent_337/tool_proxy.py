from __future__ import annotations

"""tool_proxy.py

Shim layer that exposes the *domain* helpers found in ``tools_augmented.py`` as
smolagents-compatible tools.  The agent runner simply imports the ``TOOLS`` list
from this module and wires those functions into a ``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying helper functions (already implemented in our environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    list_entities_by_category,
    list_dates_for_entity,
    list_dates_in_year,
    get_metric_value,
    get_dividend_yield,
    get_latest_date_for_metric,
)

# ---------------------------------------------------------------------------
# Thin wrappers decorated with @_make_tool so that *smolagents* can discover
# signatures & docstrings and auto-generate the JSON schemas.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of **all** entities stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of entity names (companies, indices, ETFs, …).
    """

    return list_all_entities()


@_make_tool
def list_entities_by_category_tool(category: str) -> List[str]:
    """Return entity names that belong to the specified *category* (case-insensitive).

    Args:
        category (str): Entity category, e.g. ``"Company"`` or ``"Index"``.

    Returns:
        List[str]: Names of entities whose ``category`` matches the filter.
    """

    return list_entities_by_category(category)


@_make_tool
def list_dates_for_entity_tool(entity_name: str, metric_code: str = "cumulative_return") -> List[str]:
    """List every date for which *metric_code* is available for *entity_name*.

    Args:
        entity_name (str): Target entity.
        metric_code (str, optional): Metric identifier (default ``"cumulative_return"``).

    Returns:
        List[str]: Chronologically ordered list of date strings.
    """

    return list_dates_for_entity(entity_name, metric_code=metric_code)


@_make_tool
def list_dates_in_year_tool(year: int) -> List[str]:
    """Return all stored dates that fall within calendar *year*.

    Args:
        year (int): Four-digit calendar year, e.g. ``2017``.

    Returns:
        List[str]: Date strings belonging to that year, ordered by month and day.
    """

    return list_dates_in_year(year)


@_make_tool
def get_metric_value_tool(
    entity_name: str,
    date_text: str,
    metric_code: str = "cumulative_return",
) -> float:
    """Fetch the numeric *value* of a metric for an entity on a given date.

    Args:
        entity_name (str): Name of the entity.
        date_text (str): Date string exactly as stored, e.g. ``"december 31 2017"``.
        metric_code (str, optional): Metric identifier (default ``"cumulative_return"``).

    Returns:
        float: The requested metric value.
    """

    return get_metric_value(entity_name, date_text, metric_code=metric_code)


@_make_tool
def get_dividend_yield_tool(entity_name: str, date_text: str) -> float:
    """Return *dividend yield* for the entity at the given date (mostly a distractor).

    Args:
        entity_name (str): Entity name.
        date_text (str): Date string as stored in the DB.

    Returns:
        float: Dividend-yield percentage.
    """

    return get_dividend_yield(entity_name, date_text)


@_make_tool
def get_latest_date_for_metric_tool(entity_name: str, metric_code: str = "cumulative_return") -> str:
    """Return the latest date for which *metric_code* exists for *entity_name*.

    Args:
        entity_name (str): Name of the entity.
        metric_code (str, optional): Metric identifier (default ``"cumulative_return"``).

    Returns:
        str: Date string of the most recent record.
    """

    return get_latest_date_for_metric(entity_name, metric_code=metric_code)


# ---------------------------------------------------------------------------
# Public export – list of tool callables consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_entities_tool,
    list_entities_by_category_tool,
    list_dates_for_entity_tool,
    list_dates_in_year_tool,
    get_metric_value_tool,
    get_dividend_yield_tool,
    get_latest_date_for_metric_tool,
]
