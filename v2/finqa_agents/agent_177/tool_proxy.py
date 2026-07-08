from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers implemented in *tools_augmented.py* as
smolagents-compatible tools so that they can be consumed by *agent_runner.py*.

The file follows the exact pattern expected by the smolagents library:
  1.  We import the raw helper functions from *tools_augmented.py*.
  2.  We wrap each helper with the `@tool` (aliased to `_make_tool`) decorator
      so that smolagents can auto-generate the JSON schema for arguments &
      return types.
  3.  We collect all tool functions into the *TOOLS* list, which is what
      *agent_runner.py* imports and feeds to the `ToolCallingAgent`.

ONLY this file is imported by *agent_runner.py* – nothing else in the repo –
so keep the dependency surface minimal.
"""

from typing import List, Tuple, Any

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_country_code,
    lookup_rate_type_id,
    fetch_average_rate,
    calculate_rate_difference,
    list_countries,
    list_rate_types,
    fetch_all_rates_for_country_year,
)

###############################################################################
# Primary tools needed to solve the benchmark                                #
###############################################################################

@_make_tool
def lookup_country_code_tool(country_name: str) -> str:
    """Return the ISO-style code for a given *country_name*.

    Args:
        country_name: Full country name (e.g. "United States").
    Returns:
        Two-letter country code such as "US".
    """
    return lookup_country_code(country_name)


@_make_tool
def lookup_rate_type_id_tool(rate_type_name: str) -> int:
    """Return the primary-key ID corresponding to *rate_type_name*.

    Args:
        rate_type_name: Human readable rate type (e.g. "Federal Funds").
    Returns:
        Integer ID from the *rate_types* table.
    """
    return lookup_rate_type_id(rate_type_name)


@_make_tool
def fetch_average_rate_tool(country_code: str, year: int, rate_type_id: int) -> float:
    """Fetch the average interest rate (in percent).

    Args:
        country_code: ISO-style country code like "US".
        year: Calendar year (e.g. 2009).
        rate_type_id: Numeric ID referencing *rate_types.id*.
    Returns:
        Average rate expressed as a float percentage (e.g. 1.94).
    """
    return fetch_average_rate(country_code, year, rate_type_id)


@_make_tool
def calculate_rate_difference_tool(later_year_rate: float, earlier_year_rate: float) -> float:
    """Compute *(later_year_rate − earlier_year_rate)* in percentage points.

    Args:
        later_year_rate: Rate for the later year.
        earlier_year_rate: Rate for the earlier year.
    Returns:
        Difference in percentage points (negative indicates a decline).
    """
    return calculate_rate_difference(later_year_rate, earlier_year_rate)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################

@_make_tool
def list_countries_tool() -> List[str]:
    """List all country names available in the synthetic database."""
    return list_countries()


@_make_tool
def list_rate_types_tool() -> List[str]:
    """List all available interest-rate categories."""
    return list_rate_types()


@_make_tool
def fetch_all_rates_for_country_year_tool(country_code: str, year: int) -> List[Tuple[str, float]]:
    """Return every (rate_type_name, avg_rate_percent) for *country_code* & *year*.

    Args:
        country_code: ISO-style country code (e.g. "US").
        year: Calendar year.
    Returns:
        A list of tuples with the rate type name and its average rate.
    """
    return fetch_all_rates_for_country_year(country_code, year)

###############################################################################
# Public export expected by *agent_runner.py*                                #
###############################################################################

TOOLS = [
    lookup_country_code_tool,
    lookup_rate_type_id_tool,
    fetch_average_rate_tool,
    calculate_rate_difference_tool,
    # Distractors / supplementary helpers
    list_countries_tool,
    list_rate_types_tool,
    fetch_all_rates_for_country_year_tool,
]
