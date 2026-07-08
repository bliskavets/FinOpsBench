from __future__ import annotations

"""Tool wrappers that expose the functions in *tools_augmented.py* to
smolagents' ToolCallingAgent.  Each wrapper is decorated with
@smolagents.tools.tool so that the agent can discover and invoke it via the
OpenAI tool-calling schema.

Only lightweight pass-through logic is implemented – no additional
computation is performed here.  The set mirrors the TOOLS list defined in
*tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    get_total_berths_at_year,
    list_ship_ids_delivered_between,
    get_ship_capacity_by_id,
    list_scrapped_ship_ids_between,  # distractor
    get_removed_berths_by_scrap_id,  # distractor
    get_parent_company,              # distractor
)

###############################################################################
# Core tools – required to compute the correct answer
###############################################################################


@_make_tool
def get_total_berths_at_year_tool(year: int) -> int:
    """Return the total number of cruise-fleet berths at **year-end**.

    Args:
        year: Calendar year (e.g. 2013).
    Returns:
        Total berths available globally at the end of *year*.
    """

    return get_total_berths_at_year(year)


@_make_tool
def list_ship_ids_delivered_between_tool(start_year: int, end_year: int) -> List[int]:
    """List IDs of ships delivered within an inclusive year range.

    Args:
        start_year: First year of the window (inclusive).
        end_year: Last year of the window (inclusive).
    Returns:
        Sorted list of ship IDs scheduled for delivery in the specified period.
    """

    return list_ship_ids_delivered_between(start_year, end_year)


@_make_tool
def get_ship_capacity_by_id_tool(ship_id: int) -> int:
    """Return the **incremental** berths provided by a delivered ship.

    Args:
        ship_id: Primary-key ID in *ship_deliveries* table.
    Returns:
        Additional berths that the ship contributes to the fleet.
    """

    return get_ship_capacity_by_id(ship_id)

###############################################################################
# Supplementary / distraction tools – not required for optimal plan
###############################################################################


@_make_tool
def list_scrapped_ship_ids_between_tool(start_year: int, end_year: int) -> List[int]:
    """Return IDs of ships scrapped within the given year range (noise).

    Args:
        start_year: First year in range (inclusive).
        end_year: Last year in range (inclusive).
    Returns:
        List of scrapped-ship IDs.
    """

    return list_scrapped_ship_ids_between(start_year, end_year)


@_make_tool
def get_removed_berths_by_scrap_id_tool(scrap_id: int) -> int:
    """Return berths removed from service when a ship was scrapped (noise).

    Args:
        scrap_id: ID from the *ship_scrappings* table.
    Returns:
        Number of berths taken out of service.
    """

    return get_removed_berths_by_scrap_id(scrap_id)


@_make_tool
def get_parent_company_tool(company: str) -> str:
    """Return the parent company of a cruise brand (pure distraction).

    Args:
        company: Brand / operating-company name (case sensitive).
    Returns:
        Name of the parent company.
    """

    return get_parent_company(company)

###############################################################################
# List consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    get_total_berths_at_year_tool,
    list_ship_ids_delivered_between_tool,
    get_ship_capacity_by_id_tool,
    list_scrapped_ship_ids_between_tool,  # distractor
    get_removed_berths_by_scrap_id_tool,  # distractor
    get_parent_company_tool,              # distractor
]
