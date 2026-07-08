from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the functions implemented in *tools_augmented.py* as **smolagents**
`Tool` objects so that `agent_runner.py` can import the list `TOOLS` and pass
it to the LLM agent.

Only a thin wrapper is added around every underlying helper – no extra logic
is performed here.  The wrappers merely forward the call and provide a
well-formed docstring so that *smolagents* can derive the JSON schema of the
arguments/return-types.
"""

from typing import Any, Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_business_segments,
    list_metrics,
    list_years_for_segment_metric,
    fetch_metric_value,
    convert_value_to_reporting_units,
    compute_arithmetic_mean,
    # supplementary helpers (noise / distraction)
    fetch_quarterly_backlog,
    list_all_metrics_for_segment,
)

###############################################################################
# Core tools – sufficient for solving the target task
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the short names of all Lockheed Martin business segments.

    Returns:
        A list of business-segment identifiers such as ["AERO", "MFC", "RMS"].
    """

    return list_business_segments()


@_make_tool
def list_metrics_tool() -> List[str]:
    """Return the names of all financial metrics defined in the database.

    Returns:
        A list of metric names (e.g. ["net_sales", "backlog_year_end", ...]).
    """

    return list_metrics()


@_make_tool
def list_years_for_segment_metric_tool(segment: str, metric: str) -> List[int]:
    """Return the fiscal years for which *segment* has data for *metric*.

    Args:
        segment: Business-segment short name (e.g. "MFC").
        metric:  Financial-metric name (e.g. "backlog_year_end").

    Returns:
        A list of four-digit fiscal years in ascending order.
    """

    return list_years_for_segment_metric(segment, metric)


@_make_tool
def fetch_metric_value_tool(segment: str, metric: str, year: int) -> Tuple[int, str]:
    """Fetch the (*value*, *unit*) tuple for the given segment / metric / year.

    Args:
        segment: Business-segment short name (e.g. "MFC").
        metric:  Financial-metric name (e.g. "backlog_year_end").
        year:    Fiscal year (e.g. 2013).

    Returns:
        A tuple ``(value, unit)`` where *value* is an ``int`` and *unit* is a
        string such as "USD_MILLIONS" or "USD_THOUSANDS".
    """

    return fetch_metric_value(segment, metric, year)


@_make_tool
def convert_value_to_reporting_units_tool(value: int, unit: str) -> int:
    """Convert *value* from its storage *unit* to the MD&A reporting units.

    Args:
        value: Raw monetary value pulled from the database.
        unit:  Unit string returned with the value (e.g. "USD_MILLIONS").

    Returns:
        The integer amount converted to the presentation convention used in
        the narrative (multiply millions by 10; thousands divided by 100).
    """

    return convert_value_to_reporting_units(value, unit)


@_make_tool
def compute_arithmetic_mean_tool(numbers: List[int]) -> int:
    """Compute the integer arithmetic mean of *numbers*.

    Args:
        numbers: List of integers to average.

    Returns:
        The floor of the arithmetic mean of the provided numbers.
    """

    return compute_arithmetic_mean(numbers)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def fetch_quarterly_backlog_tool(segment: str, year: int, quarter: str) -> Tuple[int, str]:
    """Return backlog for *segment* at the end of *quarter* (Q1–Q4).

    Args:
        segment: Business-segment short name.
        year:    Fiscal year (e.g. 2012).
        quarter: Quarter designator – one of "Q1", "Q2", "Q3", "Q4".

    Returns:
        (*value*, *unit*) tuple analogous to ``fetch_metric_value_tool``.
    """

    return fetch_quarterly_backlog(segment, year, quarter)


@_make_tool
def list_all_metrics_for_segment_tool(segment: str) -> Dict[str, List[int]]:
    """Return a mapping ``{metric_name → [years]}`` for which *segment* has data.

    Args:
        segment: Business-segment short name.

    Returns:
        A (potentially large) dictionary whose keys are metric names and whose
        values are lists of fiscal years.  Mostly provided as noise.
    """

    return list_all_metrics_for_segment(segment)

###############################################################################
# Public registry expected by agent_runner.py
###############################################################################

TOOLS = [
    # Core tools
    list_business_segments_tool,
    list_metrics_tool,
    list_years_for_segment_metric_tool,
    fetch_metric_value_tool,
    convert_value_to_reporting_units_tool,
    compute_arithmetic_mean_tool,
    # Supplementary
    fetch_quarterly_backlog_tool,
    list_all_metrics_for_segment_tool,
]