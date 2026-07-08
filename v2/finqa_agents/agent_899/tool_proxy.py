from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
Expose the domain-specific helper functions contained in
`tools_augmented.py` as *smolagents*-compatible tools.

Every wrapper is decorated with `@_make_tool`, which converts a vanilla
Python callable into the structured object required by
`smolagents.ToolCallingAgent`.

The public constant `TOOLS` is the list imported by *agent_runner.py*.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_metric_ids_by_keyword,
    get_metric_name,
    get_year_id,
    get_rate_for_metric_year,
    compute_percentage_point_difference,
    list_all_metrics,
    get_rates_for_metric,
)

###############################################################################
# Primary tool wrappers – one per public helper in *tools_augmented.py*       #
###############################################################################


@_make_tool
def find_metric_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Search *metric_name* values that contain **keyword** (case-insensitive).

    Args:
        keyword: Sub-string to search for, e.g. "gaap".
    Returns:
        A list of matching metric IDs. The list may be empty if no rows match.
    """
    return find_metric_ids_by_keyword(keyword)


@_make_tool
def get_metric_name_tool(metric_id: int) -> str:
    """Retrieve the full metric name associated with **metric_id**.

    Args:
        metric_id: Identifier obtained from a previous lookup.
    Returns:
        Human-readable metric name string.
    """
    return get_metric_name(metric_id)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar **year** into the database's surrogate key.

    Args:
        year: Calendar year, e.g. ``2017``.
    Returns:
        Integer surrogate ID for the provided year.
    """
    return get_year_id(year)


@_make_tool
def get_rate_for_metric_year_tool(metric_id: int, year_id: int) -> float:
    """Fetch the numeric percentage for a (**metric_id**, **year_id**) tuple.

    Args:
        metric_id: Metric identifier.
        year_id:   Surrogate year identifier (see *get_year_id_tool*).
    Returns:
        Numeric tax-rate value (e.g. ``40.1`` for *40.1%*).
    """
    return get_rate_for_metric_year(metric_id, year_id)


@_make_tool
def compute_percentage_point_difference_tool(a: float, b: float, decimals: int = 1) -> str:
    """Compute and format *(a − b)* as a percentage-point difference.

    Args:
        a: Minuend – the first numeric value.
        b: Subtrahend – the second numeric value.
        decimals: Number of decimal places in the formatted result (default ``1``).
    Returns:
        String such as "9.3%" representing the difference.
    """
    return compute_percentage_point_difference(a, b, decimals)

###############################################################################
# Supplementary / distraction tool wrappers                                  #
###############################################################################


@_make_tool
def list_all_metrics_tool() -> List[Tuple[int, str]]:
    """Return *all* ``(metric_id, metric_name)`` pairs in the database.

    Args:
    Returns:
        List containing a tuple for every metric.
    """
    return list_all_metrics()


@_make_tool
def get_rates_for_metric_tool(metric_id: int) -> List[Tuple[int, float]]:
    """Return every ``(year, rate)`` pair for **metric_id**.

    Args:
        metric_id: Identifier of the metric of interest.
    Returns:
        List of tuples where each tuple is ``(year, rate)``.
    """
    return get_rates_for_metric(metric_id)

###############################################################################
# Aggregate into the TOOLS list expected by *agent_runner.py*                 #
###############################################################################

TOOLS = [
    find_metric_ids_by_keyword_tool,
    get_metric_name_tool,
    get_year_id_tool,
    get_rate_for_metric_year_tool,
    compute_percentage_point_difference_tool,
    list_all_metrics_tool,
    get_rates_for_metric_tool,
]
