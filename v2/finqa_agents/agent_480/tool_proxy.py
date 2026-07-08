from __future__ import annotations

"""tool_proxy.py – Exposes the helpers in *tools_augmented.py* as
`@_make_tool`-decorated callables that HuggingFace’s **smolagents** library can
consume.  Every tool has a fully-described Google-style docstring so that
`smolagents` can auto-generate the JSON schema required for function-calling
models.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_facilities_by_keyword,
    get_facility_id,
    list_metrics_for_facility_year,
    get_metric_value,
    calculate_percentage,
    list_regions,
    get_facilities_in_region,
    get_random_metric_summary,
)

###############################################################################
#                           WRAPPED TOOL FUNCTIONS                           #
###############################################################################

@_make_tool
def search_facilities_by_keyword_tool(keyword: str) -> List[str]:
    """Return all facility names that contain *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search for inside the facility name.

    Returns:
        Alphabetically sorted list of matching facility names.  An empty list is
        returned when no facilities match.
    """
    return search_facilities_by_keyword(keyword)


@_make_tool
def get_facility_id_tool(facility_name: str) -> Optional[int]:
    """Resolve a facility’s internal numeric identifier.

    Args:
        facility_name: Exact name of the facility as stored in the database.

    Returns:
        The facility ID (*int*) or ``None`` when the facility cannot be found.
    """
    return get_facility_id(facility_name)


@_make_tool
def list_metrics_for_facility_year_tool(facility_id: int, fiscal_year: int) -> List[str]:
    """List all metric names recorded for *facility_id* in *fiscal_year*.

    Args:
        facility_id: Numeric identifier of the facility.
        fiscal_year: Four-digit fiscal year (e.g. ``2010``).

    Returns:
        Alphabetically sorted list of metric names.  Returns an empty list when
        the facility has no metrics for the specified year.
    """
    return list_metrics_for_facility_year(facility_id, fiscal_year)


@_make_tool
def get_metric_value_tool(
    facility_id: int,
    fiscal_year: int,
    metric_name: str,
) -> Optional[float]:
    """Retrieve the numeric value (in millions USD) for *metric_name*.

    Args:
        facility_id: Numeric identifier of the facility.
        fiscal_year: Four-digit fiscal year.
        metric_name: Name of the metric, e.g. ``"carrying_value"``.

    Returns:
        The metric value (*float*) expressed in millions of USD, or ``None`` if
        the metric is absent.
    """
    return get_metric_value(facility_id, fiscal_year, metric_name)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> Optional[float]:
    """Compute ``(part / whole) × 100`` rounded to *decimals* places.

    Args:
        part: Numerator value.
        whole: Denominator value.  If zero or ``None`` the function returns ``None``.
        decimals: Number of decimal places to round to.  Defaults to ``1``.

    Returns:
        The calculated percentage (*float*) or ``None`` when the computation is
        invalid (e.g. division by zero).
    """
    return calculate_percentage(part, whole, decimals)


@_make_tool
def list_regions_tool() -> List[str]:
    """Return all geographic regions known to the system.

    Args:
        None

    Returns:
        Alphabetically sorted list of region names.
    """
    return list_regions()


@_make_tool
def get_facilities_in_region_tool(region_name: str) -> List[str]:
    """List facilities located within *region_name*.

    Args:
        region_name: Human-readable name of the region, e.g. ``"North America"``.

    Returns:
        Alphabetically sorted list of facility names that belong to the region.
    """
    return get_facilities_in_region(region_name)


@_make_tool
def get_random_metric_summary_tool() -> str:
    """Return a randomly generated, human-readable sentence about a metric.

    Primarily provided as a distraction; not required for answering the main
    question.

    Returns:
        A single-sentence summary string.
    """
    return get_random_metric_summary()

###############################################################################
#                               TOOL REGISTRY                                #
###############################################################################

# The agent_runner.py script imports this list directly.
TOOLS = [
    search_facilities_by_keyword_tool,
    get_facility_id_tool,
    list_metrics_for_facility_year_tool,
    get_metric_value_tool,
    calculate_percentage_tool,
    list_regions_tool,
    get_facilities_in_region_tool,
    get_random_metric_summary_tool,
]
