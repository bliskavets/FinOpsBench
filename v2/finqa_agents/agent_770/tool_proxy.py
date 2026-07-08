from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every helper contained in ``tools_augmented.py`` as a *smolagents* tool
so that ``agent_runner.py`` can import them via the public ``TOOLS`` list.

Each wrapper:
  1. Simply forwards to the real implementation in *tools_augmented.py*.
  2. Is decorated with ``@smolagents.tools.tool`` so that *smolagents* can turn
     it into an OpenAI-compatible function-calling schema.
  3. Contains a doc-string with explicit *Args / Returns* sections covering
     every parameter – a requirement enforced by *smolagents*’ docstring
     parser.
"""

from typing import List, Optional

from tools_augmented import (
    list_available_segments,
    list_metrics,
    resolve_segment_id,
    resolve_metric_id,
    get_metric_value,
    get_metric_value_by_ids,
    compute_percentage_change,
    list_years_for_metric_segment,
    get_average_metric_for_segment,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Primary tools                                                               #
###############################################################################


@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return every segment name present in the synthetic finance warehouse.

    Returns:
        A list of segment names (e.g. ["corporate/other", "global consumer", ...]).
    """

    return list_available_segments()


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return every canonical metric name available in the warehouse.

    Returns:
        A list of metric names (e.g. ["total operating expenses", "net interest revenue", ...]).
    """

    return list_metrics()


@_make_tool
def resolve_segment_id_tool(segment_name: str) -> Optional[int]:
    """Map a *segment name* to its internal identifier.

    Args:
        segment_name: Human-readable segment name (case-insensitive), such as
            "corporate/other".

    Returns:
        The internal numeric ID of the segment, or ``None`` if the segment does
        not exist.
    """

    return resolve_segment_id(segment_name)


@_make_tool
def resolve_metric_id_tool(metric_name: str) -> Optional[int]:
    """Map a *metric name* to its internal identifier.

    Args:
        metric_name: Canonical metric name (case-insensitive), e.g. "total operating expenses".

    Returns:
        The internal numeric ID of the metric, or ``None`` if the metric cannot
        be found.
    """

    return resolve_metric_id(metric_name)


@_make_tool
def get_metric_value_tool(metric_name: str, segment_name: str, fiscal_year: int) -> Optional[float]:
    """Fetch the metric value (USD millions) for a given segment and fiscal year.

    Args:
        metric_name: Canonical metric name, e.g. "total operating expenses".
        segment_name: Segment for which the metric is requested, e.g. "corporate/other".
        fiscal_year: Four-digit fiscal year (e.g. 2018).

    Returns:
        The metric value in millions of USD, or ``None`` if the figure is absent.
    """

    return get_metric_value(metric_name, segment_name, fiscal_year)


@_make_tool
def get_metric_value_by_ids_tool(metric_id: int, segment_id: int, fiscal_year: int) -> Optional[float]:
    """Low-level variant of *get_metric_value_tool* that uses internal IDs.

    Args:
        metric_id: Internal ID obtained using ``resolve_metric_id_tool``.
        segment_id: Internal ID obtained using ``resolve_segment_id_tool``.
        fiscal_year: Four-digit fiscal year (e.g. 2016).

    Returns:
        The metric value in millions of USD, or ``None`` if it is not available.
    """

    return get_metric_value_by_ids(metric_id, segment_id, fiscal_year)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, round_to_int: bool = True) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        old_value: Baseline value.
        new_value: New value whose change is being measured relative to *old_value*.
        round_to_int: If ``True`` (default), the result is rounded to the nearest
            whole percent.

    Returns:
        The percentage change ``(new − old) / old × 100``. Negative numbers denote
        a decrease.
    """

    return compute_percentage_change(old_value, new_value, round_to_int)


@_make_tool
def list_years_for_metric_segment_tool(metric_name: str, segment_name: str) -> List[int]:
    """List all fiscal years for which data exists for the (metric, segment) pair.

    Args:
        metric_name: Canonical metric name.
        segment_name: Segment name.

    Returns:
        A sorted list of fiscal years (e.g. [2016, 2017, 2018]).
    """

    return list_years_for_metric_segment(metric_name, segment_name)


@_make_tool
def get_average_metric_for_segment_tool(
    metric_name: str,
    segment_name: str,
    start_year: int,
    end_year: int,
) -> Optional[float]:
    """Return the arithmetic mean of a metric for a segment across a year range.

    Args:
        metric_name: Canonical metric name.
        segment_name: Segment name.
        start_year: First fiscal year in the range (inclusive).
        end_year: Last fiscal year in the range (inclusive).

    Returns:
        The average value (USD millions) across the specified period, or
        ``None`` if no data exists in that range.
    """

    return get_average_metric_for_segment(metric_name, segment_name, start_year, end_year)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_available_segments_tool,
    list_metrics_tool,
    resolve_segment_id_tool,
    resolve_metric_id_tool,
    get_metric_value_tool,
    get_metric_value_by_ids_tool,
    compute_percentage_change_tool,
    list_years_for_metric_segment_tool,
    get_average_metric_for_segment_tool,
]
