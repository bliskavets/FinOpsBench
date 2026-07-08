from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper layer that exposes the helpers contained in ``tools_augmented``
through the *smolagents* ``@tool`` decorator so that they can be invoked by a
``ToolCallingAgent``.  The public contract expected by ``agent_runner.py`` is
that this module defines a global ``TOOLS`` variable containing **all** tool
objects that the agent is allowed to use.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_id,
    list_available_metrics,
    get_metric_value,
    get_metric_values_range,
    calculate_percentage_change,
    format_percentage,
    compute_average_metric,
)

###############################################################################
# Wrapper functions
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: Exact name of the company (e.g. "Humana Inc.").

    Returns:
        Integer company id if the company exists; otherwise ``None``.
    """

    return get_company_id(company_name)


@_make_tool
def list_available_metrics_tool(company_name: str) -> List[str]:
    """List all metric names that are recorded for *company_name*.

    Args:
        company_name: Name of the company whose metrics you wish to inspect.

    Returns:
        Alphabetically-sorted list of metric names.  An empty list indicates no
        metrics are available for that company.
    """

    return list_available_metrics(company_name)


@_make_tool
def get_metric_value_tool(company_name: str, metric_name: str, year: int) -> Optional[float]:
    """Retrieve a single metric value for a given company and year.

    Args:
        company_name: Company of interest.
        metric_name:  Canonical metric name (case-sensitive).
        year:         Calendar year to query (e.g. ``2007``).

    Returns:
        Numeric value if present; otherwise ``None``.
    """

    return get_metric_value(company_name, metric_name, year)


@_make_tool
def get_metric_values_range_tool(
    company_name: str,
    metric_name: str,
    start_year: int,
    end_year: int,
) -> List[Tuple[int, float]]:
    """Return a time-series of ``(year, value)`` tuples within a range.

    Args:
        company_name: Target company.
        metric_name:  Metric to fetch.
        start_year:   First year in the inclusive window.
        end_year:     Last year in the inclusive window.

    Returns:
        List of pairs sorted by year ascending. The list may be empty if no
        data exists for the requested span.
    """

    return get_metric_values_range(company_name, metric_name, start_year, end_year)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value (denominator).
        new_value: Updated value (numerator).

    Returns:
        Percentage change expressed as a float (e.g. ``16.97`` for 16.97%).
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 2) -> str:
    """Format *value* as a percentage string with *decimals* decimal places.

    Args:
        value:     Numeric percentage value.
        decimals:  Number of digits after the decimal point (default 2).

    Returns:
        Human-readable percentage string, e.g. ``"16.97%"``.
    """

    return format_percentage(value, decimals)


@_make_tool
def compute_average_metric_tool(
    company_name: str,
    metric_name: str,
    start_year: int,
    end_year: int,
) -> Optional[float]:
    """Compute the arithmetic mean of *metric_name* over a period.

    Args:
        company_name: Target company.
        metric_name:  Metric whose average is required.
        start_year:   First year in the inclusive range.
        end_year:     Last year in the inclusive range.

    Returns:
        Average value as ``float`` or ``None`` if no observations exist.  This
        tool is not necessary for the benchmark question but is exposed for
        completeness and to provide some "distraction" capability.
    """

    return compute_average_metric(company_name, metric_name, start_year, end_year)

###############################################################################
# Public export used by agent_runner.py
###############################################################################

TOOLS = [
    get_company_id_tool,
    list_available_metrics_tool,
    get_metric_value_tool,
    get_metric_values_range_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    compute_average_metric_tool,  # extra / noise
]
