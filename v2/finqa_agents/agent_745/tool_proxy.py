from __future__ import annotations
"""tool_proxy.py
=================
Expose the helper functions defined in *tools_augmented.py* as SmolAgents
callable tools so that `agent_runner.py` can import them and wire them into a
`ToolCallingAgent`.

Every wrapper must have a well-formed docstring because `smolagents` parses the
Google-style **Args / Returns** sections to build the JSON schema that gets sent
as an OpenAI function-call definition.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_categories_by_sector,
    get_sector_for_category,
    list_available_years_for_category,
    get_yearly_revenue,
    list_quarters,
    get_quarterly_revenue,
    get_macro_metric,
    compute_average,
)

###############################################################################
# 🛠️  Tool wrappers
###############################################################################


@_make_tool
def list_categories_by_sector_tool(sector: str) -> List[str]:
    """Return all revenue-category names that belong to *sector*.

    Args:
        sector: Name of the high-level sector (e.g. "trading", "interest").
    Returns:
        Sorted list of revenue-category strings that reside in the given
        sector.
    """
    return list_categories_by_sector(sector)


@_make_tool
def get_sector_for_category_tool(category_name: str) -> Optional[str]:
    """Return the sector associated with *category_name*.

    Args:
        category_name: Exact revenue-category label (e.g. "foreign exchange").
    Returns:
        Sector string such as "trading", or ``None`` if the category does not
        exist.
    """
    return get_sector_for_category(category_name)


@_make_tool
def list_available_years_for_category_tool(category_name: str) -> List[int]:
    """List fiscal years that contain data for *category_name*.

    Args:
        category_name: Revenue-category label whose available fiscal years are
            requested.
    Returns:
        Ascending list of fiscal-year integers for which data exists.
    """
    return list_available_years_for_category(category_name)


@_make_tool
def get_yearly_revenue_tool(category_name: str, year: int) -> Optional[float]:
    """Retrieve the yearly revenue for *category_name* in *year*.

    Args:
        category_name: Revenue-category label (e.g. "foreign exchange").
        year: Fiscal year of interest (e.g. ``2013``).
    Returns:
        Revenue amount in millions of USD, or ``None`` if absent.
    """
    return get_yearly_revenue(category_name, year)


@_make_tool
def list_quarters_tool() -> List[str]:
    """Return the canonical list of fiscal quarters.

    Args:
    Returns:
        The list ["Q1", "Q2", "Q3", "Q4"].
    """
    return list_quarters()


@_make_tool
def get_quarterly_revenue_tool(category_name: str, year: int, quarter: str) -> Optional[float]:
    """Retrieve the quarterly revenue for a category, year and quarter.

    Args:
        category_name: Revenue-category label.
        year: Fiscal year (e.g. ``2012``).
        quarter: One of "Q1", "Q2", "Q3", "Q4" (case-insensitive).
    Returns:
        Revenue amount in millions of USD, or ``None`` if unavailable.
    """
    return get_quarterly_revenue(category_name, year, quarter)


@_make_tool
def get_macro_metric_tool(year: int, metric: str) -> Optional[float]:
    """Return the macro-economic *metric* value for *year*.

    Args:
        year: Calendar year of interest.
        metric: Metric name (e.g. "GDP_GROWTH").
    Returns:
        Metric value or ``None`` if absent.
    """
    return get_macro_metric(year, metric)


@_make_tool
def compute_average_tool(values: List[float]) -> Optional[float]:
    """Compute the arithmetic mean of *values*.

    Args:
        values: Sequence of numeric values.
    Returns:
        Arithmetic mean of the list, or ``None`` if the list is empty.
    """
    return compute_average(values)

###############################################################################
# 🔗  Aggregate all wrapped tool objects into the list expected by runner
###############################################################################

TOOLS = [
    list_categories_by_sector_tool,
    get_sector_for_category_tool,
    list_available_years_for_category_tool,
    get_yearly_revenue_tool,
    list_quarters_tool,
    get_quarterly_revenue_tool,
    get_macro_metric_tool,
    compute_average_tool,
]
