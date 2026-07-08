from __future__ import annotations

"""tool_proxy.py

This module wraps the helper functions in ``tools_augmented.py`` with
`@smolagents.tools.tool` so that they can be consumed by a
``smolagents.ToolCallingAgent``.  Each wrapper’s docstring follows the
Google-style convention expected by *smolagents* – **every** argument is
explicitly documented – otherwise ``smolagents`` raises a
``DocstringParsingException`` at import time.

The list ``TOOLS`` collects all wrapped callables and is imported by the
``agent_runner.py`` script.
"""

from typing import List, Dict, Any

from tools_augmented import (
    search_plants_by_name,
    get_acquisitions_for_plant,
    get_latest_acquisition_by_acquirer,
    get_all_licenses_for_plant,
    get_current_license_expiry,
    extract_year,
    years_between,
    get_market_description,
    get_reactor_capacity,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (sufficient to solve the benchmark)                              #
###############################################################################


@_make_tool
def search_plants_by_name_tool(partial_name: str) -> List[str]:
    """Return plant names that contain *partial_name*.

    Args:
        partial_name: Case-insensitive substring to search for (e.g. "pilg").

    Returns:
        Alphabetically-sorted list of matching plant names.
    """

    return search_plants_by_name(partial_name)


@_make_tool
def get_acquisitions_for_plant_tool(plant_name: str) -> List[Dict[str, Any]]:
    """Return **all** acquisition records for a given nuclear plant.

    Args:
        plant_name: Exact plant name (e.g. "Pilgrim").

    Returns:
        A list of dictionaries.  Each dictionary contains the keys
        ``acquirer``, ``acquisition_dt`` (ISO date string) and
        ``amount_usd`` (int).
    """

    return get_acquisitions_for_plant(plant_name)


@_make_tool
def get_latest_acquisition_by_acquirer_tool(
    plant_name: str, *, acquirer: str = "Entergy Corporation"
) -> str:
    """Return the most recent acquisition date for *plant_name* by *acquirer*.

    Args:
        plant_name: Exact nuclear-plant name.
        acquirer:   Entity that purchased the asset (default: "Entergy Corporation").

    Returns:
        ISO-formatted date string (``YYYY-MM-DD``) of the latest matching
        acquisition.
    """

    return get_latest_acquisition_by_acquirer(plant_name, acquirer)


@_make_tool
def get_all_licenses_for_plant_tool(plant_name: str) -> List[Dict[str, Any]]:
    """Return every licence record (historical + current) for *plant_name*.

    Args:
        plant_name: Exact nuclear-plant name.

    Returns:
        A list of dictionaries with the keys ``license_type``, ``start_dt``,
        ``expiry_dt`` and ``status``.
    """

    return get_all_licenses_for_plant(plant_name)


@_make_tool
def get_current_license_expiry_tool(plant_name: str) -> str:
    """Return the expiry date of the *current* operating licence.

    Args:
        plant_name: Exact nuclear-plant name.

    Returns:
        ISO-formatted date string (``YYYY-MM-DD``) denoting when the current
        NRC operating licence expires.
    """

    return get_current_license_expiry(plant_name)


@_make_tool
def extract_year_tool(date_string: str) -> int:
    """Extract the calendar year from an ISO date string.

    Args:
        date_string: An ISO date string (``YYYY-MM-DD``).

    Returns:
        Four-digit integer year (e.g. ``2012``).
    """

    return extract_year(date_string)


@_make_tool
def years_between_tool(start_year: int, end_year: int) -> int:
    """Compute ``end_year − start_year`` as a non-negative integer.

    Args:
        start_year: Earlier calendar year.
        end_year:   Later calendar year.

    Returns:
        The difference in years.

    Raises:
        ValueError: If *end_year* is earlier than *start_year*.
    """

    return years_between(start_year, end_year)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_market_description_tool(market_code: str) -> str:
    """Return a human-readable description of an electricity market.

    Args:
        market_code: Market identifier such as ``"ISO-NE"`` or ``"NYISO"``.

    Returns:
        Short textual description.  *Provided as a distraction tool.*
    """

    return get_market_description(market_code)


@_make_tool
def get_reactor_capacity_tool(plant_name: str) -> int:
    """Return the gross electrical capacity (MW) for *plant_name*.

    Args:
        plant_name: Exact nuclear-plant name.

    Returns:
        Integer capacity in megawatts.  *Decoy tool – not required for the
        benchmark answer.*
    """

    return get_reactor_capacity(plant_name)

###############################################################################
# Export list                                                                 #
###############################################################################

TOOLS = [
    # Core tools
    search_plants_by_name_tool,
    get_acquisitions_for_plant_tool,
    get_latest_acquisition_by_acquirer_tool,
    get_all_licenses_for_plant_tool,
    get_current_license_expiry_tool,
    extract_year_tool,
    years_between_tool,
    # Extras / distractions
    get_market_description_tool,
    get_reactor_capacity_tool,
]
