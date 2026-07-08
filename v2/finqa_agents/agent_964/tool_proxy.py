from __future__ import annotations

"""Proxy layer that exposes every public helper in `tools_augmented.py` as a
*smolagents*-compatible tool.

Each thin wrapper simply forwards the call while providing a verbose, fully
spec-compliant docstring so that *smolagents* can auto-generate the JSON schema
required for OpenAI tool calling.  Every argument is documented in an "Args:"
section to satisfy the library’s parser.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_fiscal_years as _list_available_fiscal_years,
    list_property_types as _list_property_types,
    get_property_type_id as _get_property_type_id,
    get_properties_count as _get_properties_count,
    get_total_properties_for_year as _get_total_properties_for_year,
    calculate_percentage as _calculate_percentage,
    get_latest_fiscal_year as _get_latest_fiscal_year,
    get_average_properties_per_type as _get_average_properties_per_type,
)

################################################################################
# Primary helpers – directly required for the Welltower question
################################################################################


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return a sorted list of fiscal years present in the synthetic database.

    Args:
        None
    Returns:
        List of distinct fiscal years (e.g., ``[2015, 2016, 2017, 2018, 2019]``).
    """

    return _list_available_fiscal_years()


@_make_tool
def list_property_types_tool() -> List[str]:
    """Return all property-type names stored in the database, sorted alphabetically.

    Args:
        None
    Returns:
        List of property-type names (e.g., ``["outpatient medical", "triple-net", ...]``).
    """

    return _list_property_types()


@_make_tool
def get_property_type_id_tool(property_type_name: str) -> int:
    """Return the internal numeric ID for a given property-type name.

    Args:
        property_type_name: Human-readable name such as ``"seniors housing operating"``.

    Returns:
        Primary-key integer for the requested type, or ``0`` if not found.
    """

    return _get_property_type_id(property_type_name)


@_make_tool
def get_properties_count_tool(property_type_name: str, fiscal_year: int) -> int:
    """Return the number of properties for the specified (property type, year) pair.

    Args:
        property_type_name: Property category, e.g. ``"triple-net"``.
        fiscal_year: Four-digit fiscal year (e.g., ``2017``).

    Returns:
        Integer count of properties (``0`` if no matching row exists).
    """

    return _get_properties_count(property_type_name, fiscal_year)


@_make_tool
def get_total_properties_for_year_tool(fiscal_year: int) -> int:
    """Return the total number of properties across *all* types for a given year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., ``2017``).

    Returns:
        Sum of the ``number_of_properties`` column for the specified year.
    """

    return _get_total_properties_for_year(fiscal_year)


@_make_tool
def calculate_percentage_tool(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Return ``numerator / denominator`` formatted as a percentage string.

    Args:
        numerator: Value that represents the part.
        denominator: Value that represents the whole (must be non-zero).
        decimals: Number of decimal places in the formatted output (default ``1``).

    Returns:
        Percentage string such as ``"34.4%"``.
    """

    return _calculate_percentage(numerator, denominator, decimals)

################################################################################
# Supplementary / distraction helpers – included for completeness
################################################################################


@_make_tool
def get_latest_fiscal_year_tool() -> int:
    """Return the most recent fiscal year available in the database.

    Args:
        None
    Returns:
        Latest fiscal year (e.g., ``2019``).
    """

    return _get_latest_fiscal_year()


@_make_tool
def get_average_properties_per_type_tool(property_type_name: str) -> float:
    """Return the average property count for a type across all fiscal years.

    Args:
        property_type_name: Property category for which to compute the average.

    Returns:
        Floating-point average of ``number_of_properties`` across years.
    """

    return _get_average_properties_per_type(property_type_name)

################################################################################
# Public list consumed by `agent_runner.py`
################################################################################

TOOLS = [
    list_available_fiscal_years_tool,
    list_property_types_tool,
    get_property_type_id_tool,
    get_properties_count_tool,
    get_total_properties_for_year_tool,
    calculate_percentage_tool,
    get_latest_fiscal_year_tool,
    get_average_properties_per_type_tool,
]