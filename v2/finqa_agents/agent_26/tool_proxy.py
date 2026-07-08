from __future__ import annotations

"""tool_proxy.py

Exposes the domain-specific helper functions defined in *tools_augmented.py* as
smolagents-compatible tools.  The list `TOOLS` is imported by *agent_runner.py*
and passed to the `ToolCallingAgent`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_asset_types,
    describe_asset_type,
    list_available_years,
    list_regions,
    get_asset_amount,
    get_total_assets_by_year_and_type,
    get_total_assets_by_year_type_region,
    top_countries_by_asset,
    calculate_percentage_change,
)

###############################################################################
# Wrap every helper in a @_make_tool decorator so that smolagents can build
# JSON-schemas for their arguments / return types automatically.
###############################################################################


@_make_tool
def list_asset_types_tool() -> List[str]:
    """Return all asset-type codes present in the database.

    Returns:
        A list of asset-type codes, e.g. ["conduit_assets", "mortgage_loans"].
    """

    return list_asset_types()


@_make_tool
def describe_asset_type_tool(code: str) -> str:
    """Return the human-readable description for an asset-type code.

    Args:
        code: Asset-type code whose description is requested (e.g. "conduit_assets").

    Returns:
        Description string for the supplied asset-type code.
    """

    return describe_asset_type(code)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return the calendar years for which *any* asset data exists.

    Returns:
        A sorted list of years (e.g. [2006, 2007, 2008, 2009]).
    """

    return list_available_years()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return distinct geographical regions represented in the data.

    Returns:
        A list of region names (e.g. ["europe", "north america"].)
    """

    return list_regions()


@_make_tool
def get_asset_amount_tool(country: str, year: int, asset_type_code: str) -> float:
    """Return the asset amount for a specific country / year / asset-type.

    Args:
        country: Country name (case-insensitive, e.g. "united states").
        year:    Calendar year (e.g. 2008).
        asset_type_code: Asset-type code (e.g. "conduit_assets").

    Returns:
        Amount expressed in **billions** of USD.
    """

    return get_asset_amount(country, year, asset_type_code)


@_make_tool
def get_total_assets_by_year_and_type_tool(year: int, asset_type_code: str) -> float:
    """Return the *total* amount across all countries for a given year & asset-type.

    Args:
        year: Calendar year (e.g. 2008).
        asset_type_code: Asset-type code (e.g. "conduit_assets").

    Returns:
        Aggregate amount in billions of USD.
    """

    return get_total_assets_by_year_and_type(year, asset_type_code)


@_make_tool
def get_total_assets_by_year_type_region_tool(year: int, asset_type_code: str, region: str) -> float:
    """Return the regional total for an asset-type (primarily a distraction tool).

    Args:
        year: Calendar year.
        asset_type_code: Asset-type code.
        region: Region name (e.g. "europe").

    Returns:
        Aggregate amount in billions of USD **within** the specified region.
    """

    return get_total_assets_by_year_type_region(year, asset_type_code, region)


@_make_tool
def top_countries_by_asset_tool(year: int, asset_type_code: str, top_n: int = 5) -> List[Tuple[str, float]]:
    """Return the top-N countries by amount for a particular asset-type & year.

    Args:
        year: Calendar year.
        asset_type_code: Asset-type code.
        top_n: Number of countries to return (default = 5).

    Returns:
        A list of (country, amount) tuples sorted by descending amount.
    """

    return top_countries_by_asset(year, asset_type_code, top_n)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Compute and format the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer value.
        old_value: The original / comparison value.

    Returns:
        A percentage string with one decimal place and a trailing '%', e.g. "-16.8%".
    """

    return calculate_percentage_change(new_value, old_value)


###############################################################################
# Bundle everything into the list expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_asset_types_tool,
    describe_asset_type_tool,
    list_available_years_tool,
    list_regions_tool,
    get_asset_amount_tool,
    get_total_assets_by_year_and_type_tool,
    get_total_assets_by_year_type_region_tool,
    top_countries_by_asset_tool,
    calculate_percentage_change_tool,
]
