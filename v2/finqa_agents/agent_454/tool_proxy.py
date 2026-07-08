from __future__ import annotations

"""tool_proxy.py
This module exposes the **exact** same tools that exist in `tools_augmented.py`
so that `agent_runner.py` can import them via the `TOOLS` variable.
Each public function from `tools_augmented.py` is wrapped with the
`@smolagents.tools.tool` decorator so that a *smolagents* `ToolCallingAgent`
can invoke it.
"""

from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party import – decorator used by *smolagents* for tool registration
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain logic lives in tools_augmented.py.  We simply delegate to it.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_id,
    get_company_berths,
    list_regions,
    get_region_berths,
    get_total_global_berths,
    compute_percentage,
    get_average_company_berths,
)

###############################################################################
# Tool wrappers – one per public function in *tools_augmented.py*            #
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of all cruise-line names.

    Returns:
        List[str]: Company names available in the synthetic database.
    """
    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Resolve the internal identifier of a cruise company.

    Args:
        company_name (str): Exact (case-insensitive) name of the cruise line.

    Returns:
        Optional[int]: Numeric *company_id* if the company exists, otherwise None.
    """
    return get_company_id(company_name)


@_make_tool
def get_company_berths_tool(company_id: int, year: int) -> int:
    """Retrieve the berth capacity for a given cruise company in a year.

    Args:
        company_id (int): Identifier obtained via get_company_id_tool.
        year (int): Calendar year, e.g. 2013.

    Returns:
        int: Number of berths for the company in that year.
    """
    return get_company_berths(company_id, year)


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the list of geographical regions tracked in the dataset.

    Returns:
        List[str]: Region names such as "North America", "Europe", etc.
    """
    return list_regions()


@_make_tool
def get_region_berths_tool(region_name: str, year: int) -> int:
    """Return the berth count attributed to *region_name* in *year*.

    Args:
        region_name (str): Geographical region (case-insensitive name).
        year (int): Calendar year.

    Returns:
        int: Berth total for the specified region and year (0 if missing).
    """
    return get_region_berths(region_name, year)


@_make_tool
def get_total_global_berths_tool(year: int) -> int:
    """Return the worldwide weighted-average berth capacity for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        int: Sum of berths across all regions for the given year.
    """
    return get_total_global_berths(year)


@_make_tool
def compute_percentage_tool(part: float, whole: float) -> float:
    """Express *part* as a percentage of *whole*.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value.

    Returns:
        float: Percentage in the 0–100 range (returns 0.0 if *whole* is zero).
    """
    return compute_percentage(part, whole)


@_make_tool
def get_average_company_berths_tool(year: int) -> float:
    """Return the mean berth count across all cruise lines for *year*.

    This tool is usually *not* required for the headline question but is
    provided to increase the agent's search space.

    Args:
        year (int): Calendar year.

    Returns:
        float: Average berth count across all companies for that year.
    """
    return get_average_company_berths(year)

###############################################################################
# List of tools to be imported by agent_runner.py                            #
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    get_company_berths_tool,
    list_regions_tool,
    get_region_berths_tool,
    get_total_global_berths_tool,
    compute_percentage_tool,
    get_average_company_berths_tool,
]
