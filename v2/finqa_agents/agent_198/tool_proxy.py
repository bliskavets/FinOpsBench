from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in *tools_augmented.py* as
proper *smolagents* tools so that they can be consumed by the generic
`agent_runner.py` script.  Each wrapper keeps the public signature of the
underlying helper while providing a detailed docstring that allows
*smolagents* to auto-generate the JSON schema required for tool calling.
"""

from typing import Any, Dict, List, Optional

from tools_augmented import (
    list_categories,
    get_metrics_by_category,
    search_metrics,
    list_available_years,
    get_metric_amount,
    get_year_note,
    get_quarterly_breakdown,
    list_all_metrics,
)

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

################################################################################
# Wrapper helpers – one per underlying function
################################################################################


@_make_tool
def list_categories_tool() -> List[str]:
    """Return every top-level metric *category* stored in the DB.

    Returns:
        Alphabetically sorted list with the category names.
    """

    return list_categories()


@_make_tool
def get_metrics_by_category_tool(category_name: str) -> List[str]:
    """Return all metric names that belong to *category_name*.

    Args:
        category_name: Exact name of a category as stored in the database.

    Returns:
        Alphabetically sorted list of metric names residing in that category.
        If the supplied category does not exist, an empty list is returned.
    """

    return get_metrics_by_category(category_name)


@_make_tool
def search_metrics_tool(keyword: str) -> List[str]:
    """Case-insensitive substring search across metric names.

    Args:
        keyword: Sub-string to look for inside metric names.

    Returns:
        Alphabetically sorted list of every metric whose name contains the
        supplied *keyword* (comparison is case-insensitive).
    """

    return search_metrics(keyword)


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all fiscal years for which any metric data exists.

    Returns:
        Sorted list (ascending) of four-digit fiscal years.
    """

    return list_available_years()


@_make_tool
def get_metric_amount_tool(metric_name: str, year: int) -> Optional[int]:
    """Retrieve the amount (in millions USD) for *metric_name* in *year*.

    Args:
        metric_name: Exact metric name as stored in the DB.
        year:        Four-digit fiscal year (e.g. 2018).

    Returns:
        The amount as an ``int`` (millions of dollars) if the metric/year
        pair exists; otherwise ``None``.
    """

    return get_metric_amount(metric_name, year)


@_make_tool
def get_year_note_tool(year: int) -> Optional[str]:
    """Return the qualitative note (if any) associated with *year*.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Free-text note string or ``None`` if no note is stored.
    """

    return get_year_note(year)


@_make_tool
def get_quarterly_breakdown_tool(metric_name: str, fiscal_year: int) -> List[Dict[str, Any]]:
    """Return Q1-Q4 breakdown for *metric_name* in *fiscal_year*.

    Args:
        metric_name: Metric whose quarterly amounts are requested.
        fiscal_year: Four-digit fiscal year.

    Returns:
        List of dictionaries of the form ``{"quarter": <int>, "amount_mn": <int>}``.
        An empty list is returned when no data exists.
    """

    return get_quarterly_breakdown(metric_name, fiscal_year)


@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return **all** metric names present in the database.

    Returns:
        Alphabetically sorted list of every metric name.
    """

    return list_all_metrics()

################################################################################
# Public tool registry – imported by *agent_runner.py*
################################################################################

TOOLS = [
    list_categories_tool,
    get_metrics_by_category_tool,
    search_metrics_tool,
    list_available_years_tool,
    get_metric_amount_tool,
    get_year_note_tool,
    get_quarterly_breakdown_tool,
    list_all_metrics_tool,
]
