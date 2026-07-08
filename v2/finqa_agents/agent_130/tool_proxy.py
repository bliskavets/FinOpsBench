from __future__ import annotations

"""tool_proxy.py – Expose the domain helpers from *tools_augmented.py* as
`smolagents`-compatible tools.

smolagents’ `@tool` decorator validates the docstring of each function: every
parameter **must** be documented under an "Args:" section (Google-style) and a
"Returns:" section is also required.  The previous version was missing some of
those fields which caused a `DocstringParsingException` at import time.  This
revision adds complete, explicit docstrings for all wrapped helpers so that the
schema generation step succeeds.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_metrics,
    find_metric_ids_by_keyword,
    get_metric_value,
    get_metric_series,
    calculate_growth_rate,
    compute_year_over_year_growth,
    get_metric_description,
    get_average_metric_value,
    get_year_with_max_value,
)

###############################################################################
# Primary domain-centric tools
###############################################################################


@_make_tool
def list_available_metrics_tool() -> List[Tuple[str, str]]:
    """Return the catalog of metrics stored in the database.

    Returns:
        list[tuple[str, str]]: Each tuple contains ``(metric_id, description)``.
    """

    return list_available_metrics()


@_make_tool
def find_metric_ids_by_keyword_tool(keyword: str) -> List[str]:
    """Search metric *descriptions* for a keyword (case-insensitive).

    Args:
        keyword: Sub-string to search for inside the description column.  For
            example, ``"fair value"``.

    Returns:
        list[str]: All matching ``metric_id`` strings.  The list may be empty
        if no description contains the keyword.
    """

    return find_metric_ids_by_keyword(keyword)


@_make_tool
def get_metric_value_tool(metric_id: str, year: int) -> float:
    """Fetch the numeric value for *metric_id* in a given *year*.

    Args:
        metric_id: Identifier from the metrics catalogue (e.g. ``"fair_value"``).
        year: Calendar year, e.g. ``2009``.

    Returns:
        float: The stored value for that (metric_id, year) pair.
    """

    return get_metric_value(metric_id, year)


@_make_tool
def get_metric_series_tool(metric_id: str, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping ``{year: value}`` over an inclusive range of years.

    Args:
        metric_id: The metric identifier.
        start_year: First calendar year in the range (inclusive).
        end_year: Last calendar year in the range (inclusive).

    Returns:
        dict[int, float]: Mapping from year to numeric value for every year
        that has data between *start_year* and *end_year*.
    """

    return get_metric_series(metric_id, start_year, end_year)


@_make_tool
def calculate_growth_rate_tool(current_value: float, previous_value: float) -> float:
    """Compute percentage growth from *previous_value* to *current_value*.

    Args:
        current_value: The value in the current period.
        previous_value: The value in the previous period.

    Returns:
        float: Growth rate as a percentage rounded to one decimal place.  For
        example ``-44.9`` represents **-44.9 %**.
    """

    return calculate_growth_rate(current_value, previous_value)


@_make_tool
def compute_year_over_year_growth_tool(metric_id: str, year: int) -> float:
    """Wrapper that returns YoY growth for a metric.

    Args:
        metric_id: Identifier of the metric whose growth is to be computed.
        year: The year for which to compute growth versus *year-1*.

    Returns:
        float: Percentage change from the previous year to *year*, rounded to
        one decimal place.
    """

    return compute_year_over_year_growth(metric_id, year)


@_make_tool
def get_metric_description_tool(metric_id: str) -> str:
    """Retrieve the human-readable description for *metric_id*.

    Args:
        metric_id: Identifier whose description is requested.

    Returns:
        str: Description text associated with the metric.
    """

    return get_metric_description(metric_id)

###############################################################################
# Auxiliary / distractor tools (not required for the optimal reasoning chain)
###############################################################################


@_make_tool
def get_average_metric_value_tool(metric_id: str, start_year: int, end_year: int) -> float:
    """Return the arithmetic mean of a metric over a period.

    Args:
        metric_id: Metric identifier.
        start_year: First year in the range (inclusive).
        end_year: Last year in the range (inclusive).

    Returns:
        float: Average value rounded to two decimal places.
    """

    return get_average_metric_value(metric_id, start_year, end_year)


@_make_tool
def get_year_with_max_value_tool(metric_id: str, start_year: int, end_year: int) -> int:
    """Return the year with the maximum value for a metric within a range.

    Args:
        metric_id: Metric identifier.
        start_year: First year in the range (inclusive).
        end_year: Last year in the range (inclusive).

    Returns:
        int: The year in which the metric achieves its highest value between
        *start_year* and *end_year*.
    """

    return get_year_with_max_value(metric_id, start_year, end_year)

###############################################################################
# List exported for agent_runner.py
###############################################################################

TOOLS = [
    list_available_metrics_tool,
    find_metric_ids_by_keyword_tool,
    get_metric_value_tool,
    get_metric_series_tool,
    calculate_growth_rate_tool,
    compute_year_over_year_growth_tool,
    get_metric_description_tool,
    get_average_metric_value_tool,
    get_year_with_max_value_tool,
]