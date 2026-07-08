from __future__ import annotations

"""tool_proxy.py
Expose every public helper in tools_augmented.py as a *smol-agents* Tool so
that agent_runner.py can import the list `TOOLS` and pass it to the LLM
agent.

The @_make_tool decorator from `smolagents.tools` generates a `Tool` object
whose JSON schema is inferred from the wrapped function’s signature **and its
Google-style docstring**.  Missing argument descriptions break schema
creation, therefore every wrapper below contains explicit *Args* / *Returns*
sections.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# Domain-level business functions implemented in tools_augmented.py
from tools_augmented import (
    calculate_percentage,
    get_company_capability_for_fuel,
    get_company_fuel_capabilities,
    get_projected_summer_peak,
    list_all_company_names,
    list_company_franchise_regions,
    list_entergy_related_company_names,
    list_supported_fuel_types,
    sum_values,
)

###############################################################################
# Core analytical tools                                                       #
###############################################################################


@_make_tool
def list_all_company_names_tool() -> List[str]:
    """Return **every** company name stored in the synthetic database.

    Args:
        None
    Returns:
        A list of company names (strings) sorted alphabetically.
    """

    return list_all_company_names()


@_make_tool
def list_entergy_related_company_names_tool() -> List[str]:
    """Return the names of companies that are part of the Entergy system.

    Logic – a company is deemed Entergy-related if its name starts with the
    substring ``"entergy "`` **or** is exactly ``"system energy"``.

    Args:
        None
    Returns:
        Alphabetically-sorted list of company names (strings).
    """

    return list_entergy_related_company_names()


@_make_tool
def list_supported_fuel_types_tool() -> List[str]:
    """Return the universe of fuel types found in the database.

    Args:
        None
    Returns:
        List of fuel-type names (e.g. ``"nuclear"``, ``"gas/oil"`` …).
    """

    return list_supported_fuel_types()


@_make_tool
def get_company_fuel_capabilities_tool(company_name: str) -> Dict[str, float]:
    """Return a mapping of **all** fuel-type capabilities for one company.

    Args:
        company_name: Exact company name as stored in the DB (case sensitive).
    Returns:
        Dictionary where the keys are fuel-type names and the values are
        dependable load-carrying capabilities expressed in megawatts (float).
    """

    return get_company_fuel_capabilities(company_name)


@_make_tool
def get_company_capability_for_fuel_tool(company_name: str, fuel_type: str) -> float:
    """Return the MW capability *company_name* has for *fuel_type*.

    Args:
        company_name: Exact company name (e.g. ``"entergy arkansas"``).
        fuel_type:    Fuel-type name (e.g. ``"nuclear"``).
    Returns:
        Float representing the capability in megawatts.  If the company has no
        units of the requested fuel, **0.0** is returned.
    """

    return get_company_capability_for_fuel(company_name, fuel_type)


@_make_tool
def sum_values_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        numbers: List of numeric values (float or int).
    Returns:
        The sum of *numbers* as a float.
    """

    return sum_values(numbers)


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float) -> str:
    """Convert a ratio to a percentage string with one decimal place.

    Args:
        numerator:   Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).
    Returns:
        Percentage string formatted like ``"23.8%"``.
    """

    return calculate_percentage(numerator, denominator)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def list_company_franchise_regions_tool(company_name: str) -> List[str]:
    """Return the regions where *company_name* holds a franchise.

    Args:
        company_name: Exact company name.
    Returns:
        List of franchise region names (strings).  Mostly irrelevant to the
        core task but exposed for completeness.
    """

    return list_company_franchise_regions(company_name)


@_make_tool
def get_projected_summer_peak_tool(company_name: str, year: int) -> float:
    """Return the projected summer-peak load for *company_name* in *year*.

    Args:
        company_name: Exact company name.
        year:         Four-digit calendar year (e.g. 2024).
    Returns:
        Projected summer-peak demand in megawatts as a float.  Provided mainly
        as a distraction tool.
    """

    return get_projected_summer_peak(company_name, year)

###############################################################################
# Export the list expected by agent_runner.py                                  #
###############################################################################

TOOLS = [
    list_all_company_names_tool,
    list_entergy_related_company_names_tool,
    list_supported_fuel_types_tool,
    get_company_fuel_capabilities_tool,
    get_company_capability_for_fuel_tool,
    sum_values_tool,
    calculate_percentage_tool,
    list_company_franchise_regions_tool,
    get_projected_summer_peak_tool,
]