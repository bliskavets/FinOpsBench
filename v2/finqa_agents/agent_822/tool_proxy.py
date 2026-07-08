from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around tools_augmented.py

Each helper function from tools_augmented.py is wrapped with the
@smolagents.tools.tool decorator so that a *smolagents* ToolCallingAgent can
invoke it.  The wrapped callables are collected in the public ``TOOLS`` list
that agent_runner.py imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_all_entities,
    search_entities,
    get_metrics_for_entity,
    get_metric_description,
    get_years_available,
    get_value,
    subtract_values,
    get_latest_value,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Wrapper functions (docstrings include explicit Args / Returns sections so
# *smolagents* can autogenerate JSON schema without error).
# ---------------------------------------------------------------------------


@_make_tool
def get_all_entities_tool() -> List[str]:
    """Return every entity name stored in the database.

    Args:
        None

    Returns:
        List[str]: Alphabetically-sorted list of entity names.
    """
    return get_all_entities()


@_make_tool
def search_entities_tool(keyword: str) -> List[str]:
    """Find entity names that contain *keyword*.

    Args:
        keyword (str): Sub-string to search for (case-insensitive).

    Returns:
        List[str]: Matching entity names sorted alphabetically.
    """
    return search_entities(keyword)


@_make_tool
def get_metrics_for_entity_tool(entity_name: str) -> List[str]:
    """List metric names that have data for *entity_name*.

    Args:
        entity_name (str): Exact entity name (e.g., "Group Inc.").

    Returns:
        List[str]: Available metric names for the entity.
    """
    return get_metrics_for_entity(entity_name)


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Retrieve the description text associated with a metric.

    Args:
        metric_name (str): Name of the metric (e.g., "risk_weighted_assets").

    Returns:
        str: Human-readable description stored in the DB.
    """
    return get_metric_description(metric_name)


@_make_tool
def get_years_available_tool(entity_name: str, metric_name: str) -> List[int]:
    """Return the fiscal years for which measurements exist.

    Args:
        entity_name (str): Entity to query.
        metric_name (str): Metric to query.

    Returns:
        List[int]: Sorted list of years with data for the pair.
    """
    return get_years_available(entity_name, metric_name)


@_make_tool
def get_value_tool(entity_name: str, metric_name: str, year: int) -> int:
    """Fetch the numeric value for a specific (entity, metric, year) triple.

    Args:
        entity_name (str): Entity name.
        metric_name (str): Metric name.
        year (int): Four-digit fiscal year.

    Returns:
        int: Value in *millions* of USD.
    """
    return get_value(entity_name, metric_name, year)


@_make_tool
def subtract_values_tool(later_year_value: int, earlier_year_value: int) -> int:
    """Compute a simple arithmetic difference (later − earlier).

    Args:
        later_year_value (int): Numeric value for the later year.
        earlier_year_value (int): Numeric value for the earlier year.

    Returns:
        int: ``later_year_value − earlier_year_value``.
    """
    return subtract_values(later_year_value, earlier_year_value)

# -------------------------- Supplementary tools ---------------------------


@_make_tool
def get_latest_value_tool(entity_name: str, metric_name: str) -> int:
    """Return the most recent value available for a given metric.

    Args:
        entity_name (str): Entity to query.
        metric_name (str): Metric to query.

    Returns:
        int: Latest available value (millions of USD).
    """
    return get_latest_value(entity_name, metric_name)


@_make_tool
def compute_percentage_change_tool(later: int, earlier: int) -> float:
    """Compute percentage change from *earlier* to *later*.

    Args:
        later (int): Later-year value (numerator).
        earlier (int): Earlier-year value (denominator).

    Returns:
        float: Percentage change rounded to two decimals.
    """
    return compute_percentage_change(later, earlier)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_all_entities_tool,
    search_entities_tool,
    get_metrics_for_entity_tool,
    get_metric_description_tool,
    get_years_available_tool,
    get_value_tool,
    subtract_values_tool,
    get_latest_value_tool,
    compute_percentage_change_tool,
]
