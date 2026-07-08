from __future__ import annotations

"""tool_proxy.py
This module exposes the exact same public toolbox that is described in
agent_system_prompt.txt so that *agent_runner.py* can import it and wire the
functions into a `smolagents.ToolCallingAgent`.

Each low-level function lives in *tools_augmented.py*.  Here we wrap every one
of them with the `@tool` decorator supplied by *smolagents* and collect the
wrapped callables inside the global `TOOLS` list expected by *agent_runner.py*.
"""

from typing import List

# ---------------------------------------------------------------------------
# Third-party (provided by evaluation harness)
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific back-end functions to be wrapped
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_regions,
    list_business_lines,
    list_fiscal_years,
    get_vehicle_count_by_region_and_year,
    sum_vehicle_counts_across_regions,
    compute_ratio,
    get_average_vehicle_age,
    get_most_recent_year,
)

###############################################################################
# Primary tools – required for solving the task                               #
###############################################################################

@_make_tool
def list_regions_tool() -> List[str]:
    """Return every geographical region stored in the database.

    Args:
        None
    Returns:
        List[str]: A list of region names (e.g., ["North", "South", ...]).
    """
    return list_regions()


@_make_tool
def list_business_lines_tool() -> List[str]:
    """Return all business-line identifiers present in the dataset.

    Args:
        None
    Returns:
        List[str]: For example ["residential", "large-container", ...].
    """
    return list_business_lines()


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return the fiscal years for which data exist (ascending order).

    Args:
        None
    Returns:
        List[int]: E.g. [2015, 2016, 2017, 2018].
    """
    return list_fiscal_years()


@_make_tool
def get_vehicle_count_by_region_and_year_tool(business_line: str, region: str, year: int) -> int:
    """Vehicle count for a specific (business_line, region, year) triple.

    Args:
        business_line (str): Business line such as "residential".
        region (str):        Region name such as "North".
        year (int):          Fiscal year, e.g. 2017.
    Returns:
        int: Number of vehicles for the requested slice.
    """
    return get_vehicle_count_by_region_and_year(business_line, region, year)


@_make_tool
def sum_vehicle_counts_across_regions_tool(business_line: str, year: int) -> int:
    """Total vehicle count across *all* regions for the given line and year.

    Args:
        business_line (str): Business line identifier.
        year (int):          Fiscal year.
    Returns:
        int: Aggregated vehicle count.
    """
    return sum_vehicle_counts_across_regions(business_line, year)


@_make_tool
def compute_ratio_tool(numerator: int, denominator: int, ndigits: int = 2) -> float:
    """Compute (numerator / denominator) rounded to *ndigits* decimal places.

    Args:
        numerator (int):   Numerator value.
        denominator (int): Denominator value.
        ndigits (int):     Decimal places – default 2.
    Returns:
        float: Rounded ratio.
    """
    return compute_ratio(numerator, denominator, ndigits)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution  #
###############################################################################

@_make_tool
def get_average_vehicle_age_tool(business_line: str, year: int) -> float:
    """Return the mean vehicle age (years) for a business line in a year.

    Args:
        business_line (str): Business line identifier.
        year (int):          Fiscal year.
    Returns:
        float: Average vehicle age.
    """
    return get_average_vehicle_age(business_line, year)


@_make_tool
def get_most_recent_year_tool() -> int:
    """Return the latest fiscal year present in the database.

    Args:
        None
    Returns:
        int: Most recent year, e.g. 2018.
    """
    return get_most_recent_year()

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_regions_tool,
    list_business_lines_tool,
    list_fiscal_years_tool,
    get_vehicle_count_by_region_and_year_tool,
    sum_vehicle_counts_across_regions_tool,
    compute_ratio_tool,
    # distraction tools
    get_average_vehicle_age_tool,
    get_most_recent_year_tool,
]
