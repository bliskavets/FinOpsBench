from __future__ import annotations

"""tool_proxy.py
This module exposes the *callable* tool objects that the smolagents
`ToolCallingAgent` expects.  Each exported function is a thin wrapper
around an underlying helper in ``tools_augmented.py`` and is decorated
with ``@_make_tool`` so that smolagents can automatically derive a JSON
schema for tool calling.

The list called ``TOOLS`` is what ``agent_runner.py`` imports and passes
into the agent constructor.
"""

from typing import List, Union, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers – imported from the real implementation module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segments,
    get_segment_id,
    list_metric_types,
    get_metric_type_id,
    list_years_for_segment,
    get_metric_value,
    compute_average,
    get_random_segment,
    get_random_metric_type,
    get_metric_value_by_names,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_segments_tool() -> List[str]:
    """Return all business segment names in alphabetical order."""

    return list_segments()


@_make_tool
def get_segment_id_tool(name: str) -> int:
    """Return the internal numeric identifier for a business segment.

    Args:
        name: Exact name of the business segment (e.g., "Space Systems").

    Returns:
        Surrogate key (segment_id) used inside the database.
    """

    return get_segment_id(name)


@_make_tool
def list_metric_types_tool() -> List[str]:
    """Return all available financial metric type names in alphabetical order."""

    return list_metric_types()


@_make_tool
def get_metric_type_id_tool(metric_name: str) -> int:
    """Return the internal numeric identifier for a financial metric.

    Args:
        metric_name: Name of the metric (e.g., "operating_profit").

    Returns:
        Surrogate key (metric_type_id) for the requested metric.
    """

    return get_metric_type_id(metric_name)


@_make_tool
def list_years_for_segment_tool(segment_name: str) -> List[int]:
    """List every fiscal year that has *any* metric recorded for the segment.

    Args:
        segment_name: Business segment name of interest.

    Returns:
        Sorted list of four-digit years.
    """

    return list_years_for_segment(segment_name)


@_make_tool
def get_metric_value_tool(segment_id: int, metric_type_id: int, year: int) -> float:
    """Retrieve a specific metric value.

    Args:
        segment_id: Numeric ID of the business segment.
        metric_type_id: Numeric ID of the metric type.
        year: Four-digit fiscal year (e.g., 2013).

    Returns:
        The metric value stored in the database (float).
    """

    return get_metric_value(segment_id, metric_type_id, year)


@_make_tool
def compute_average_tool(numbers: List[Union[int, float]]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: Non-empty list of numeric values.

    Returns:
        Arithmetic mean (float).
    """

    return compute_average(numbers)

###############################################################################
# Supplemental / distractor tools – not required for the optimal plan
###############################################################################


@_make_tool
def get_random_segment_tool() -> str:
    """Return a random business segment name (distraction utility)."""

    return get_random_segment()


@_make_tool
def get_random_metric_type_tool() -> str:
    """Return a random metric type name (distraction utility)."""

    return get_random_metric_type()


@_make_tool
def get_metric_value_by_names_tool(segment_name: str, metric_name: str, year: int) -> Optional[float]:
    """Convenience wrapper that fetches a metric value using *names* instead of IDs.

    Args:
        segment_name: Business segment name (e.g., "Space Systems").
        metric_name:  Metric type name (e.g., "operating_profit").
        year:         Four-digit fiscal year.

    Returns:
        Metric value if found, else ``None``.
    """

    return get_metric_value_by_names(segment_name, metric_name, year)


# ---------------------------------------------------------------------------
# Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_segments_tool,
    get_segment_id_tool,
    list_metric_types_tool,
    get_metric_type_id_tool,
    list_years_for_segment_tool,
    get_metric_value_tool,
    compute_average_tool,
    # Distractors below – harmless extras
    get_random_segment_tool,
    get_random_metric_type_tool,
    get_metric_value_by_names_tool,
]