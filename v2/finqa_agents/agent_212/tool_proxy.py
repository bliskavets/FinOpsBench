from __future__ import annotations

"""tool_proxy.py

Expose the helper functions defined in *tools_augmented.py* as
`smolagents`-compatible tools.  Every public function is wrapped with the
`@smolagents.tools.tool` decorator **and** contains a fully-specified
docstring so that `smolagents` can auto-generate the JSON schema that is sent
to the LLM.

The runner (agent_runner.py) simply does

    from tool_proxy import TOOLS

and passes this list to the `ToolCallingAgent`, so we only need to ensure that
`TOOLS` contains the wrapped callables in the desired order.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    list_regions,
    get_countries_in_region,
    get_country_name,
    get_new_sites_for_country,
    get_acquired_and_constructed,
)

###############################################################################
# Wrapped helper functions                                                    #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which site statistics exist.

    Args:
    Returns:
        A list of integer fiscal years present in the database, ordered
        ascendingly (e.g. ``[2008, 2009, 2010, 2011]``).
    """

    return list_available_years()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the distinct *region* labels present in the database.

    Typical region values are ``"domestic"`` and ``"international"``.

    Args:
    Returns:
        A list of region strings found in the ``countries`` table.
    """

    return list_regions()


@_make_tool
def get_countries_in_region_tool(region: str) -> List[str]:
    """Return ISO-3166 country codes that belong to *region*.

    Args:
        region: The region label to query (case-insensitive), for example
            ``"domestic"`` or ``"international"``.

    Returns:
        A list of two-letter ISO country codes (e.g. ``["US"]``) that belong
        to the supplied ``region``.
    """

    return get_countries_in_region(region)


@_make_tool
def get_country_name_tool(country_code: str) -> str:
    """Return the full country name for an ISO-3166 code.

    Args:
        country_code: Two-letter ISO country code such as ``"US"``.

    Returns:
        The human-readable country name corresponding to ``country_code``
        (e.g. ``"United States"``).
    """

    return get_country_name(country_code)


@_make_tool
def get_new_sites_for_country_tool(year: int, country_code: str) -> int:
    """Return the total number of **new sites** for a given *(year, country)*.

    The count returned is *acquired + constructed* sites.

    Args:
        year: Fiscal year of interest (e.g. ``2010``).
        country_code: Two-letter ISO country code (e.g. ``"US"``).

    Returns:
        An integer representing the total number of new sites for the given
        ``(year, country_code)`` pair.
    """

    return get_new_sites_for_country(year, country_code)


@_make_tool
def get_acquired_and_constructed_tool(year: int, country_code: str) -> Tuple[int, int]:  # type: ignore[override]
    """Return a tuple ``(acquired, constructed)`` for a *(year, country)*.

    Args:
        year: Fiscal year of interest (e.g. ``2010``).
        country_code: Two-letter ISO country code (e.g. ``"US"``).

    Returns:
        A tuple ``(acquired, constructed)`` containing two integers—the number
        of sites **acquired** and the number **constructed**—for the supplied
        ``(year, country_code)``.
    """

    return get_acquired_and_constructed(year, country_code)

###############################################################################
# List exported to the runner                                                 #
###############################################################################

TOOLS = [
    list_available_years_tool,
    list_regions_tool,
    get_countries_in_region_tool,
    get_country_name_tool,
    get_new_sites_for_country_tool,
    get_acquired_and_constructed_tool,
]
