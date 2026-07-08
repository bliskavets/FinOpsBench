from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose all *domain* helper functions contained in ``tools_augmented.py`` as
smolagents-compatible tools so that they can be consumed by the generic
``agent_runner.py``.

Each helper is wrapped with the ``@_make_tool`` decorator provided by the
*smolagents* package.  The wrappers purposefully keep the original call
signatures so that the agent has full visibility into the required parameters
and the returned data types, while the implementation simply delegates to the
corresponding function in ``tools_augmented``.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (actual business logic lives inside tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_percentage,
    fetch_financial_value,
    get_all_metrics_for_segment,
    get_metric_id,
    get_segment_id,
    list_metrics,
    list_segments,
)

###############################################################################
#                             ──  Tool wrappers  ──                           #
###############################################################################


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the numeric id of a business segment.

    Args:
        segment_name: Human-readable segment name (e.g., "Theme Parks").

    Returns:
        Internal integer identifier for the requested segment.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Return the numeric id of a financial metric.

    Args:
        metric_name: Human-readable metric name (e.g., "revenue").

    Returns:
        Internal integer identifier for the requested metric.
    """

    return get_metric_id(metric_name)


@_make_tool
def fetch_financial_value_tool(year: int, segment_id: int, metric_id: int) -> float:  # noqa: D401, E501
    """Fetch the numeric value for a (year, segment, metric) triple.

    Args:
        year: Fiscal year (e.g., 2014).
        segment_id: Segment id obtained via ``get_segment_id_tool``.
        metric_id: Metric id obtained via ``get_metric_id_tool``.

    Returns:
        Numeric value (in millions of USD) matching the provided keys.
    """

    return fetch_financial_value(year, segment_id, metric_id)


@_make_tool
def calculate_percentage_tool(
    numerator: float, denominator: float, round_to_whole: bool = True
) -> str:  # noqa: D401, E501
    """Return *numerator ÷ denominator* expressed as a percentage string.

    Args:
        numerator: The numerator of the fraction.
        denominator: The denominator of the fraction (must not be zero).
        round_to_whole: If ``True`` (default) the result is rounded to the
            nearest whole number; otherwise two decimal places are kept.

    Returns:
        Percentage formatted as a string followed by the "%" sign.
    """

    return calculate_percentage(numerator, denominator, round_to_whole)


# --------------------------- Exploratory helpers --------------------------- #


@_make_tool
def list_segments_tool() -> List[str]:  # noqa: D401
    """List all business segments present in the database.

    Returns:
        Alphabetically-sorted list of segment names.
    """

    return list_segments()


@_make_tool
def list_metrics_tool() -> List[str]:  # noqa: D401
    """List all financial metrics available in the database.

    Returns:
        Alphabetically-sorted list of metric names.
    """

    return list_metrics()


@_make_tool
def get_all_metrics_for_segment_tool(year: int, segment_name: str) -> Dict[str, float]:  # noqa: D401, E501
    """Return every (metric, value) pair reported for a segment in a year.

    Args:
        year: Fiscal year of interest (e.g., 2014).
        segment_name: Human-readable segment name (e.g., "Theme Parks").

    Returns:
        A mapping ``{metric_name: value}`` for the requested segment-year.
    """

    return get_all_metrics_for_segment(year, segment_name)


###############################################################################
#                            ──  Tool registry  ──                            #
###############################################################################

TOOLS = [
    get_segment_id_tool,
    get_metric_id_tool,
    fetch_financial_value_tool,
    calculate_percentage_tool,
    list_segments_tool,
    list_metrics_tool,
    get_all_metrics_for_segment_tool,
]
