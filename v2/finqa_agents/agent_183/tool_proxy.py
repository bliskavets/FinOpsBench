from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This file adapts the PUBLIC helper functions defined in *tools_augmented.py*
so that they can be used by HuggingFace’s *smolagents* library.

Each domain-specific function is wrapped with the ``@tool`` decorator that
*smolagents* expects.  The wrapped callables are gathered into the ``TOOLS``
list which is imported by *agent_runner.py*.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw domain functions (no LLM specific dependencies) ------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_dates,
    list_facility_types,
    list_regions,
    get_record_ids,
    get_square_feet_by_record,
    sum_square_feet,
    format_percentage,
    get_latest_square_feet,
)

###############################################################################
# Wrap each domain function so that *smolagents* can introspect it ############
###############################################################################

@_make_tool
def list_reporting_dates_tool() -> List[str]:
    """Return every reporting date (ISO yyyy-mm-dd) present in the database."""

    return list_reporting_dates()


@_make_tool
def list_facility_types_tool() -> List[str]:
    """Return the different facility-type names stored (e.g. owned, leased)."""

    return list_facility_types()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the geographic regions represented in the dataset."""

    return list_regions()


@_make_tool
def get_record_ids_tool(facility_type: str, region: str, report_date: str) -> List[int]:
    """Return facilities.row IDs that match *(facility_type, region, report_date)*.

    Args:
        facility_type: For example "owned" or "leased".
        region: Geographic region, e.g. "United States".
        report_date: ISO date string (YYYY-MM-DD).
    Returns:
        A list of integer primary-key IDs (may be empty).
    """

    return get_record_ids(facility_type, region, report_date)


@_make_tool
def get_square_feet_by_record_tool(record_id: int) -> float:
    """Return square-footage (in millions) for a single facilities record.

    Args:
        record_id: Primary-key ID from the *facilities* table.
    Returns:
        Square footage expressed in millions (float). 0.0 if ID not found.
    """

    return get_square_feet_by_record(record_id)


@_make_tool
def sum_square_feet_tool(record_ids: List[int]) -> float:
    """Sum square-footage (in millions) for the provided facilities IDs.

    Args:
        record_ids: List of integer IDs.
    Returns:
        Aggregate square footage (float). Returns 0.0 when list empty.
    """

    return sum_square_feet(record_ids)


@_make_tool
def format_percentage_tool(numerator: float, denominator: float) -> str:
    """Convert *numerator/denominator* into a percentage string (e.g. "56%").

    Args:
        numerator: Numerator value.
        denominator: Denominator value (must be non-zero).
    Returns:
        Percentage rounded to the nearest whole number, suffixed with "%".
    """

    return format_percentage(numerator, denominator)


# ---------------------------------------------------------------------------
# Supplementary / decoy tool – not strictly required for the optimal answer --
# ---------------------------------------------------------------------------

@_make_tool
def get_latest_square_feet_tool(facility_type: str, region: str) -> float:
    """Return square footage for the most recent date for *(facility_type, region)*.

    This function can be useful for trend analyses but is a potential decoy
    for the present task.

    Args:
        facility_type: e.g. "owned".
        region: e.g. "Europe".
    Returns:
        Square footage (millions) aggregated for the latest reporting date.
    """

    return get_latest_square_feet(facility_type, region)


###############################################################################
# Export list of all tool functions ------------------------------------------
###############################################################################

TOOLS = [
    list_reporting_dates_tool,
    list_facility_types_tool,
    list_regions_tool,
    get_record_ids_tool,
    get_square_feet_by_record_tool,
    sum_square_feet_tool,
    format_percentage_tool,
    get_latest_square_feet_tool,
]