"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the *tools_augmented* helpers as OpenAI-style callable tools for
`smolagents`.  Each wrapper’s docstring explicitly lists *Args* / *Returns*
so that `smolagents` can auto-generate the JSON schema required for
function-calling chat models.
"""
from __future__ import annotations

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-specific helpers imported from the synthetic scenario toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_region_id_by_name,
    get_facility_type_id_by_name,
    get_square_feet_millions,
    convert_ratio_to_percentage,
    list_region_groups,
    get_years_with_metrics,
)

###############################################################################
# Primary tools – required to solve the task
###############################################################################


@_make_tool
def get_region_id_by_name_tool(region_name: str) -> int:  # noqa: D401
    """Return the internal identifier of a *region*.

    Args:
        region_name: Human-readable region name (case-insensitive); e.g.
            "United States", "Germany".
    Returns:
        Integer primary-key of the matching region in the database.
    """

    return get_region_id_by_name(region_name)


@_make_tool
def get_facility_type_id_by_name_tool(type_name: str) -> int:  # noqa: D401
    """Return the internal identifier of a *facility type*.

    Args:
        type_name: Facility-type label such as "owned", "leased", or "total"
            (case-insensitive).
    Returns:
        Integer primary-key of the matching facility-type record.
    """

    return get_facility_type_id_by_name(type_name)


@_make_tool
def get_square_feet_millions_tool(
    region_id: int, facility_type_id: int, year: int
) -> float:  # noqa: D401,E501
    """Retrieve facility floor-space (in *millions* of square feet).

    Args:
        region_id: Primary-key of the geographic region.
        facility_type_id: Primary-key of the facility-type (owned / leased / total).
        year: Fiscal year of interest (e.g., 2016).
    Returns:
        Floating-point number representing square feet in *millions*.
    """

    return get_square_feet_millions(region_id, facility_type_id, year)


@_make_tool
def convert_ratio_to_percentage_tool(
    numerator: float, denominator: float, decimals: int = 1
) -> str:  # noqa: D401,E501
    """Convert a ratio into a formatted percentage string.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio.
        decimals: Number of decimal places to include; default is **1**.
    Returns:
        Percentage string (e.g. "92.6%").
    """

    return convert_ratio_to_percentage(numerator, denominator, decimals)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal plan
###############################################################################


@_make_tool
def list_region_groups_tool() -> Dict[str, List[str]]:  # noqa: D401
    """Return a mapping of region-group names to their member regions.

    Args:
    Returns:
        Dictionary where each key is a *region_group* (e.g. "Europe") and each
        value is the list of region names in that group.
    """

    return list_region_groups()


@_make_tool
def get_years_with_metrics_tool(region_id: int) -> List[int]:  # noqa: D401
    """List fiscal years for which metrics exist for the specified region.

    Args:
        region_id: Primary-key of the geographic region.
    Returns:
        Sorted list of fiscal years present in the database for *region_id*.
    """

    return get_years_with_metrics(region_id)


# ---------------------------------------------------------------------------
#  Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_region_id_by_name_tool,
    get_facility_type_id_by_name_tool,
    get_square_feet_millions_tool,
    convert_ratio_to_percentage_tool,
    list_region_groups_tool,
    get_years_with_metrics_tool,
]
