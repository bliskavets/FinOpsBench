from __future__ import annotations

"""tool_proxy.py – exposes the helper functions from tools_augmented.py as
smolagents-compatible *Tool* objects so that agent_runner.py can import the
`TOOLS` list and wire them into a ToolCallingAgent.
"""

from typing import List

from tools_augmented import (
    list_available_tax_metrics,
    list_years_for_metric,
    get_tax_metric_value,
    compute_average,
    compute_median,
    list_available_segments,
    get_segment_effective_tax_rate,
)

# ---------------------------------------------------------------------------
# smolagents decorator – turns a normal Python callable into a Tool object.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool


@_make_tool
def list_available_tax_metrics_tool() -> List[str]:
    """Return the full set of metric names stored in the synthetic finance DB.

    Returns:
        A list of metric names (strings) sorted alphabetically.
    """

    return list_available_tax_metrics()


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """List every fiscal year that has a value for *metric_name*.

    Args:
        metric_name: Exact name of the metric, e.g.
            "effective income tax rate on continuing operations".

    Returns:
        A list of years (integers) sorted in ascending order.
    """

    return list_years_for_metric(metric_name)


@_make_tool
def get_tax_metric_value_tool(metric_name: str, year: int) -> float:
    """Fetch the numeric value stored for *metric_name* in *year*.

    Args:
        metric_name: Metric whose value is requested.
        year: Fiscal year of interest (e.g., 2012).

    Returns:
        The metric value as a float.  Rate-type metrics are stored as raw
        percentages (e.g., 74.0 stands for 74 percent).
    """

    return get_tax_metric_value(metric_name, year)


@_make_tool
def compute_average_tool(numbers: List[float]) -> float:
    """Return the arithmetic mean of *numbers*.

    Args:
        numbers: Non-empty list of numeric values.

    Returns:
        The average of the supplied numbers.
    """

    return compute_average(numbers)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal reasoning
# path but made available to replicate the original tool set exactly.
# ---------------------------------------------------------------------------


@_make_tool
def compute_median_tool(numbers: List[float]) -> float:
    """Return the median of *numbers* (auxiliary statistic).

    Args:
        numbers: Non-empty list of floats.

    Returns:
        The median value.
    """

    return compute_median(numbers)


@_make_tool
def list_available_segments_tool() -> List[str]:
    """List business segments that have segment-level tax data (decoy).

    Returns:
        A list of segment names as strings.
    """

    return list_available_segments()


@_make_tool
def get_segment_effective_tax_rate_tool(year: int, segment: str) -> float:
    """Return the segment-specific effective tax rate (distraction tool).

    Args:
        year: Fiscal year (e.g., 2012).
        segment: Segment identifier obtained from
            ``list_available_segments_tool``.

    Returns:
        Segment-level effective tax rate expressed as a percentage.
    """

    return get_segment_effective_tax_rate(year, segment)


# ---------------------------------------------------------------------------
# Public export – the exact list of Tool objects that agent_runner.py expects.
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_tax_metrics_tool,
    list_years_for_metric_tool,
    get_tax_metric_value_tool,
    compute_average_tool,
    # Extras / decoys
    compute_median_tool,
    list_available_segments_tool,
    get_segment_effective_tax_rate_tool,
]
