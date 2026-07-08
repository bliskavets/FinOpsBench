from __future__ import annotations

"""tool_proxy.py – bridges the raw helper functions in *tools_augmented.py*
with HuggingFace's *smolagents* by wrapping every helper with the
`@smolagents.tools.tool` decorator.

The *only* public symbol that `agent_runner.py` relies on is `TOOLS`, a list
containing every wrapped callable (objects of type `smolagents.Tool`).
"""

from typing import List, Dict, Any

from tools_augmented import (
    list_fiscal_years,
    list_property_types_for_year,
    get_num_properties,
    get_net_operating_income,
    get_percentage_noi,
    get_property_snapshot,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (needed for the canonical solution)                              #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years for which portfolio data exist.

    Returns:
        List[int]: Sorted list of fiscal years (ascending).
    """

    return list_fiscal_years()


@_make_tool
def list_property_types_for_year_tool(fiscal_year: int) -> List[str]:
    """Return the property categories present in a given fiscal year.

    Args:
        fiscal_year: Fiscal year whose property-type breakdown is requested.

    Returns:
        List[str]: Property-type names (lower-cased) for *fiscal_year*.
    """

    return list_property_types_for_year(fiscal_year)


@_make_tool
def get_num_properties_tool(fiscal_year: int, property_type: str) -> int:
    """Return number of properties for *property_type* in *fiscal_year*.

    Args:
        fiscal_year: Target fiscal year (e.g., ``2016``).
        property_type: Property category whose property count is desired.

    Returns:
        int: Count of properties belonging to the slice.
    """

    return get_num_properties(fiscal_year, property_type)

###############################################################################
# Supplementary tools (not strictly required – add flexibility / noise)       #
###############################################################################


@_make_tool
def get_net_operating_income_tool(fiscal_year: int, property_type: str) -> float:
    """Return net operating income (NOI) for the specified slice.

    Args:
        fiscal_year: Fiscal year of interest (e.g., ``2016``).
        property_type: Property category (case-insensitive).

    Returns:
        float: NOI in *thousands* of U.S. dollars.
    """

    return get_net_operating_income(fiscal_year, property_type)


@_make_tool
def get_percentage_noi_tool(fiscal_year: int, property_type: str) -> float:
    """Return the percentage share of NOI for the specified slice.

    Args:
        fiscal_year: Fiscal year of interest.
        property_type: Property category.

    Returns:
        float: Share of total NOI represented by the slice (percentage).
    """

    return get_percentage_noi(fiscal_year, property_type)


@_make_tool
def get_property_snapshot_tool(fiscal_year: int, property_type: str) -> Dict[str, Any]:
    """Return a dictionary bundling the key metrics for the slice.

    Args:
        fiscal_year: Fiscal year of interest.
        property_type: Property category.

    Returns:
        Dict[str, Any]: Dictionary with keys ``num_properties``,
        ``net_operating_income`` (USD thousands) and ``percentage_noi``.
    """

    return get_property_snapshot(fiscal_year, property_type)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    list_property_types_for_year_tool,
    get_num_properties_tool,
    get_net_operating_income_tool,
    get_percentage_noi_tool,
    get_property_snapshot_tool,
]
