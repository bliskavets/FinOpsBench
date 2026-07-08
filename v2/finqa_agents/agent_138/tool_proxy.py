from __future__ import annotations

"""tool_proxy.py

This file exposes the *exact* set of callable tools that the agent runner
(`agent_runner.py`) expects.  Every tool is a very thin wrapper around the
corresponding helper implemented in `tools_augmented.py`, but decorated with
`@_make_tool` so that the *smolagents* framework can auto-generate the JSON
schemas required for function-calling chat models.

Only these wrappers (and the aggregated `TOOLS` list at the bottom) are
imported by `agent_runner.py`; no other code is executed at import time.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level domain helpers (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_segments,
    list_metrics_for_segment,
    get_segment_metric_value,
    get_metric_timeseries,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Public wrappers – one per helper
# ---------------------------------------------------------------------------


@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return the business segments stored in the finance database.

    Returns:
        List[str]: Alphabetically sorted segment names (e.g. ["Aeronautics", "Space Systems" …]).
    """

    return list_available_segments()


@_make_tool
def list_metrics_for_segment_tool(segment: str) -> List[str]:
    """List the metrics that are tracked for a given segment.

    Args:
        segment (str): Exact segment name, as returned by
            `list_available_segments_tool`.

    Returns:
        List[str]: Metric identifiers sorted alphabetically.
    """

    return list_metrics_for_segment(segment)


@_make_tool
def get_segment_metric_value_tool(year: int, segment: str, metric: str) -> float:
    """Fetch the numeric value stored for (year, segment, metric).

    Args:
        year (int): Fiscal year (e.g. 2015).
        segment (str): Business segment name (case-sensitive).
        metric (str): Metric identifier (case-insensitive).

    Returns:
        float: Numeric value found in the database.
    """

    return get_segment_metric_value(year, segment, metric)


@_make_tool
def get_metric_timeseries_tool(
    segment: str, metric: str, start_year: int, end_year: int
) -> Dict[int, float]:
    """Retrieve a {year → value} mapping for consecutive years.

    Args:
        segment (str): Business segment name.
        metric (str): Metric identifier.
        start_year (int): First year in the interval (inclusive).
        end_year (int): Last year in the interval (inclusive).

    Returns:
        Dict[int, float]: Mapping from each year in the interval to its value.
    """

    return get_metric_timeseries(segment, metric, start_year, end_year)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float, precision: int = 1) -> str:
    """Compute and format the percentage change from *start_value* to *end_value*.

    Args:
        start_value (float): Baseline value.
        end_value   (float): Comparison value.
        precision   (int, optional): Decimal places to keep (default = 1).

    Returns:
        str: Formatted percentage string (e.g. "-1.1%", "3.0%").
    """

    return calculate_percentage_change(start_value, end_value, precision)


# ---------------------------------------------------------------------------
# Aggregate the tools in the exact order we want to expose them.
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_segments_tool,
    list_metrics_for_segment_tool,
    get_segment_metric_value_tool,
    get_metric_timeseries_tool,
    calculate_percentage_change_tool,
]
