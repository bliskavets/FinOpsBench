from __future__ import annotations

"""tool_proxy.py – Thin wrappers that expose *tools_augmented.py* helper
functions to a smolagents `ToolCallingAgent`.

Each wrapper is decorated with `@_make_tool` which converts the plain Python
callable into a `Tool` object that smolagents can reason over.  We purposely
mirror **all** public helpers from tools_augmented.py so that an external
agent (see *agent_runner.py*) has access to the complete toolbox.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_segment_id,
    get_metric_id,
    fetch_amount,
    get_amount_by_names,
    compute_percentage,
    list_all_segments,
    list_metrics_by_category,
    get_currency_info,
)

###############################################################################
# Core tools – essential for solving the target question
###############################################################################


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the *segment_id* that matches **segment_name**.

    Args:
        segment_name: Human-readable business-segment name (case-insensitive).

    Returns:
        Integer identifier corresponding to *segment_name*.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Return the *metric_id* that matches **metric_name**.

    Args:
        metric_name: Full metric label, e.g. "total net revenues" (case-insensitive).

    Returns:
        Integer identifier corresponding to *metric_name*.
    """

    return get_metric_id(metric_name)


@_make_tool
def fetch_amount_tool(metric_id: int, segment_id: int, year: int) -> float:  # noqa: D401
    """Retrieve the numeric amount (in millions USD) for a single data point.

    Args:
        metric_id: Identifier obtained via *get_metric_id_tool*.
        segment_id: Identifier obtained via *get_segment_id_tool*.
        year: Fiscal year (e.g., 2014).

    Returns:
        The amount in millions of USD for the specified (metric, segment, year).
    """

    return fetch_amount(metric_id, segment_id, year)


@_make_tool
def get_amount_by_names_tool(metric_name: str, segment_name: str, year: int) -> float:  # noqa: D401
    """Convenience wrapper – resolve *names* then fetch the amount.

    Args:
        metric_name: Metric label.
        segment_name: Segment label.
        year: Fiscal year.

    Returns:
        Numeric amount in millions of USD.
    """

    return get_amount_by_names(metric_name, segment_name, year)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> float:  # noqa: D401
    """Compute what percentage *part* represents of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value.

    Returns:
        Percentage rounded to two decimal places.
    """

    return compute_percentage(part, whole)

###############################################################################
# Supplementary / distraction tools
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:  # noqa: D401
    """Return every business-segment name available in the database.

    Returns:
        Alphabetically-sorted list of segment names.
    """

    return list_all_segments()


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """List metric names that fall under a given *category*.

    Args:
        category: Metric category filter, e.g. "Revenue" or "Expense".

    Returns:
        List of metric names within the specified category.
    """

    return list_metrics_by_category(category)


@_make_tool
def get_currency_info_tool(code: str) -> Dict[str, str]:  # noqa: D401
    """Fetch meta-data for a particular ISO currency code (distractor).

    Args:
        code: ISO-4217 currency code, e.g. "USD".

    Returns:
        Dictionary with keys ``code``, ``full_name`` and ``symbol``.
    """

    return get_currency_info(code)

###############################################################################
# Exported list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    get_segment_id_tool,
    get_metric_id_tool,
    fetch_amount_tool,
    get_amount_by_names_tool,
    compute_percentage_tool,
    list_all_segments_tool,          # noise
    list_metrics_by_category_tool,   # noise
    get_currency_info_tool,          # noise
]
