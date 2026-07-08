from __future__ import annotations

"""tool_proxy.py
=================
Expose the domain-specific helper functions implemented in *tools_augmented.py*
so that they can be invoked by a HuggingFace *smolagents* `ToolCallingAgent`.
Each helper is wrapped with `@_make_tool`, which converts the regular Python
function into an object that the agent can call.  All wrapped callables are
collected in the `TOOLS` list – this is what `agent_runner.py` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_reporting_dates,
    get_latest_reporting_date,
    get_business_lines,
    get_vehicle_count,
    get_total_fleet_size,
    get_average_age,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################


@_make_tool
def list_all_reporting_dates_tool() -> List[str]:
    """Return every distinct reporting date stored in the *fleet_counts* table."""

    return list_all_reporting_dates()


@_make_tool
def get_latest_reporting_date_tool() -> str:
    """Return the most recent (maximum) reporting date present in the database."""

    return get_latest_reporting_date()


@_make_tool
def get_business_lines_tool() -> List[str]:
    """Return a list of all business-line names (e.g., "residential")."""

    return get_business_lines()


@_make_tool
def get_vehicle_count_tool(line_of_business: str, reporting_date: str) -> int:
    """Return the vehicle count for *line_of_business* on *reporting_date*.

    Args:
        line_of_business: Business-line identifier such as "residential" or
            "commercial" (case-insensitive).
        reporting_date: Snapshot date in ISO format (YYYY-MM-DD).

    Returns:
        Number of vehicles for the requested line and date.
    """

    return get_vehicle_count(line_of_business, reporting_date)


@_make_tool
def get_total_fleet_size_tool(reporting_date: str) -> int:
    """Return the total fleet size (across all business lines) on *reporting_date*.

    Args:
        reporting_date: Snapshot date in ISO format (e.g. "2014-12-31").

    Returns:
        Sum of vehicles across all business lines for the specified date.
    """

    return get_total_fleet_size(reporting_date)


@_make_tool
def get_average_age_tool(line_of_business: str, reporting_date: str) -> float:
    """Return the average vehicle age (in years) for the specified inputs.

    Args:
        line_of_business: Name of the business line (e.g., "industrial").
        reporting_date: Snapshot date in ISO format (YYYY-MM-DD).

    Returns:
        Average vehicle age expressed in *years*.
    """

    return get_average_age(line_of_business, reporting_date)


###############################################################################
# Registry that *agent_runner.py* will import                                 #
###############################################################################

TOOLS = [
    list_all_reporting_dates_tool,
    get_latest_reporting_date_tool,
    get_business_lines_tool,
    get_vehicle_count_tool,
    get_total_fleet_size_tool,
    get_average_age_tool,
]
