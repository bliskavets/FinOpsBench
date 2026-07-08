from __future__ import annotations
"""tool_proxy.py
Expose the augmented-finance toolbox to *smolagents* by decorating the
underlying business-logic functions with the ``@_make_tool`` decorator.
Each wrapper’s docstring follows the Google-style format expected by
*smolagents* so that JSON schemas for tool calling can be generated
without errors.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level implementations – imported from our synthetic toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    get_metric_description,
    get_available_years_for_metric,
    get_consolidated_metric_value,
    get_segment_metric_value,
    calculate_delta,
)

# ---------------------------------------------------------------------------
# Decorated proxy functions (LLM-callable tools)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return every canonical metric keyword in the finance database.

    Returns:
        List[str]: Alphabetically sorted list of metric names such as
        ``"inventory"`` or ``"cash_cash_equivalents_and_short_term_investments"``.
    """

    return list_all_metrics()


@_make_tool
def get_metric_description_tool(metric_name: str) -> str:
    """Fetch a plain-English description for a metric keyword.

    Args:
        metric_name: The canonical metric name whose meaning you want to
            look up, e.g. ``"inventory"``.

    Returns:
        str: Human-readable description stored in the database.
    """

    return get_metric_description(metric_name)


@_make_tool
def get_available_years_for_metric_tool(metric_name: str) -> List[int]:
    """List fiscal years that have consolidated data for *metric_name*.

    Args:
        metric_name: Canonical metric keyword (see ``list_all_metrics_tool``).

    Returns:
        List[int]: Sorted list of years, for example ``[2006, 2007, 2008]``.
    """

    return get_available_years_for_metric(metric_name)


@_make_tool
def get_consolidated_metric_value_tool(year: int, metric_name: str) -> int:
    """Return consolidated company-wide value of *metric_name* for *year*.

    Args:
        year: Fiscal year of interest, e.g. ``2008``.
        metric_name: Canonical metric keyword.

    Returns:
        int: Recorded value expressed in millions of U.S. dollars.
    """

    return get_consolidated_metric_value(year, metric_name)


@_make_tool
def get_segment_metric_value_tool(segment_name: str, year: int, metric_name: str) -> int:
    """Return the metric value for a specific geographical segment.

    Args:
        segment_name: Name of the segment, e.g. ``"Americas"``.
        year: Fiscal year, e.g. ``2008``.
        metric_name: Canonical metric keyword.

    Returns:
        int: Value in millions of dollars for the given (segment, year, metric).
    """

    return get_segment_metric_value(segment_name, year, metric_name)


@_make_tool
def calculate_delta_tool(value_later: int, value_earlier: int) -> int:
    """Compute a simple difference ``value_later − value_earlier``.

    Args:
        value_later: Numeric value for the later period.
        value_earlier: Numeric value for the earlier period.

    Returns:
        int: Arithmetic difference between the two inputs.
    """

    return calculate_delta(value_later, value_earlier)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_metrics_tool,
    get_metric_description_tool,
    get_available_years_for_metric_tool,
    get_consolidated_metric_value_tool,
    get_segment_metric_value_tool,
    calculate_delta_tool,
]
