from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the *smolagents* compliant Tool objects that wrap the useful helper
functions found in `tools_augmented.py`.

The runner script (`agent_runner.py`) simply does:
    from tool_proxy import TOOLS
and forwards this list to the `ToolCallingAgent`.  Therefore this file only
needs to (1) import our low-level helpers, (2) wrap each one with the
`@tool` decorator provided by *smolagents*, and (3) collect the resulting
objects in a list named `TOOLS`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (  # core, supplementary & distractor helpers
    get_vehicle_count_by_business_line,
    get_fuel_mix_percentage,
    list_all_business_lines,
    get_average_vehicle_age,
    get_corporate_kpi,
    list_all_kpis,
    get_facility_next_audit_date,
)

###############################################################################
# Core task-critical tools
###############################################################################


@_make_tool
def get_vehicle_count_by_business_line_tool(line_name: str) -> int:
    """Return the *vehicle count* for the specified business line.

    Args:
        line_name: Case-insensitive name of the business line (e.g., "residential").
    Returns:
        Number of vehicles operating in the requested business line.
    """

    return get_vehicle_count_by_business_line(line_name)


@_make_tool
def get_fuel_mix_percentage_tool(fuel_name: str) -> float:
    """Return the fleet-wide percentage share of the given fuel type.

    Args:
        fuel_name: Fuel identifier such as "cng", "diesel", etc.
    Returns:
        Percentage (0-100) of the fleet that runs on this fuel.
    """

    return get_fuel_mix_percentage(fuel_name)


###############################################################################
# Supplementary / convenience tools (not strictly needed for the answer)
###############################################################################


@_make_tool
def list_all_business_lines_tool() -> List[str]:
    """List all business line names present in the database.

    Returns:
        Alphabetically sorted list of business-line names.
    """

    return list_all_business_lines()


@_make_tool
def get_average_vehicle_age_tool(line_name: str) -> float:
    """Return the **average vehicle age** for the specified business line.

    Args:
        line_name: Name of the business line (case-insensitive).
    Returns:
        Average vehicle age in years.
    """

    return get_average_vehicle_age(line_name)


@_make_tool
def get_corporate_kpi_tool(kpi_name: str) -> float:
    """Return a fleet-level KPI value stored in the corporate_kpi table.

    Args:
        kpi_name: KPI identifier, e.g. "fleet_total_vehicle_count".
    Returns:
        KPI value as float.
    """

    return get_corporate_kpi(kpi_name)


@_make_tool
def list_all_kpis_tool() -> List[Tuple[str, float]]:
    """Return all corporate KPI name/value pairs (mostly a distraction)."""

    return list_all_kpis()


###############################################################################
# Red-herring / noise tool – unnecessary but available
###############################################################################


@_make_tool
def get_facility_next_audit_date_tool(facility_id: int) -> str:
    """Return the next audit date for a maintenance facility (irrelevant).

    Args:
        facility_id: Numeric facility identifier.
    Returns:
        Next audit date in ISO format (YYYY-MM-DD).
    """

    return get_facility_next_audit_date(facility_id)


###############################################################################
# Public list of Tool objects expected by `agent_runner.py`
###############################################################################

TOOLS = [
    # core tools
    get_vehicle_count_by_business_line_tool,
    get_fuel_mix_percentage_tool,
    # supplementary
    list_all_business_lines_tool,
    get_average_vehicle_age_tool,
    get_corporate_kpi_tool,
    list_all_kpis_tool,
    # distractor
    get_facility_next_audit_date_tool,
]
