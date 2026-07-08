from __future__ import annotations

"""tool_proxy.py – exposes the public helpers in tools_augmented.py as
smolagents-compatible tools.

The *smolagents* library is very strict about docstring format: every
parameter has to be documented under an ``Args:`` section (Google style) and
there must be an accompanying ``Returns:`` section.  The previous version of
this file used NumPy-style docstrings, so *smolagents* failed to build the
OpenAI-functions JSON schema.  The docstrings below follow the exact pattern
used in the official smolagents examples.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_entities,
    list_entities_by_category,
    list_available_metrics,
    get_years_with_metric,
    get_metric_value,
    get_latest_common_year,
    compare_entities_on_metric,
    did_outperform,
)

###############################################################################
# Tool wrappers – *every* public helper from tools_augmented.py
###############################################################################


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the name of every entity (company or index) in the database.

    Args:
    Returns:
        A list containing the exact names of all entities, sorted
        alphabetically.
    """

    return list_all_entities()


@_make_tool
def list_entities_by_category_tool(category: str) -> List[str]:
    """Return the entities that belong to *category*.

    Args:
        category: The category to filter on – normally ``"company"`` or
            ``"index"`` (case-insensitive).
    Returns:
        A list of entity names that have the requested category, sorted
        alphabetically.  If the category does not exist, an empty list is
        returned.
    """

    return list_entities_by_category(category)


@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return all metric names that are tracked in the dataset.

    Args:
    Returns:
        A list of metric identifiers such as ``"cumulative_total_return"`` or
        ``"closing_price"``.
    """

    return list_available_metrics()


@_make_tool
def get_years_with_metric_tool(entity: str, metric: str) -> List[int]:
    """Return the fiscal years for which *entity* has data for *metric*.

    Args:
        entity: Exact name of the entity (e.g. ``"jpmorgan chase"``).
        metric: Metric identifier (e.g. ``"cumulative_total_return"``).
    Returns:
        A sorted list of integer years.  If either the entity or the metric
        does not exist, an empty list is returned.
    """

    return get_years_with_metric(entity, metric)


@_make_tool
def get_metric_value_tool(entity: str, metric: str, year: int) -> Optional[float]:
    """Return *metric*'s numeric value for *entity* in *year*.

    Args:
        entity: The entity whose data is requested.
        metric: The metric to retrieve.
        year:   Four-digit fiscal year.
    Returns:
        The numeric value if it exists, otherwise ``None``.
    """

    return get_metric_value(entity, metric, year)


@_make_tool
def get_latest_common_year_tool(entity_a: str, entity_b: str, metric: str) -> Optional[int]:
    """Return the most recent year for which *both* entities have data for *metric*.

    Args:
        entity_a: Name of the first entity.
        entity_b: Name of the second entity.
        metric:   Metric identifier that must be present for both entities.
    Returns:
        The latest common year as an integer, or ``None`` if there is no such
        year.
    """

    return get_latest_common_year(entity_a, entity_b, metric)


@_make_tool
def compare_entities_on_metric_tool(
    entity_a: str,
    entity_b: str,
    metric: str,
    year: int,
) -> Optional[str]:
    """Compare two entities on a given *metric* and *year*.

    Args:
        entity_a: First entity name (the comparison is from the perspective of
            this entity).
        entity_b: Second entity name.
        metric:   Metric identifier.
        year:     Fiscal year for the comparison.
    Returns:
        One of ``"greater"``, ``"less"`` or ``"equal"`` depending on whether
        *entity_a*'s value is higher, lower or the same as *entity_b*'s.  If
        any value is missing, ``None`` is returned.
    """

    return compare_entities_on_metric(entity_a, entity_b, metric, year)


@_make_tool
def did_outperform_tool(
    entity_a: str,
    entity_b: str,
    metric: str = "cumulative_total_return",
) -> Optional[bool]:
    """Determine whether *entity_a* out-performed *entity_b* on *metric*.

    The comparison is carried out in the latest year for which both entities
    have data for the chosen metric.

    Args:
        entity_a: Name of the first entity (the one being evaluated).
        entity_b: Name of the benchmark entity.
        metric:   Metric identifier.  Defaults to ``"cumulative_total_return"``.
    Returns:
        ``True``  if *entity_a* out-performed *entity_b*.
        ``False`` if it under-performed or matched exactly.
        ``None``  if there is no year with data for both entities.
    """

    return did_outperform(entity_a, entity_b, metric)


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_all_entities_tool,
    list_entities_by_category_tool,
    list_available_metrics_tool,
    get_years_with_metric_tool,
    get_metric_value_tool,
    get_latest_common_year_tool,
    compare_entities_on_metric_tool,
    did_outperform_tool,
]
