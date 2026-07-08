from __future__ import annotations

"""Proxy module that exposes the domain-specific functions contained in
`tools_augmented.py` as *smolagents* compatible tools.

The agent_runner.py script imports the list ``TOOLS`` from this file and feeds
it to the `ToolCallingAgent`.  Each entry in that list must therefore be a
function already decorated with ``@smolagents.tools.tool`` so that
*smolagents* can auto-generate a JSON schema and call the function at run-
time.
"""

from typing import List

# ---------------------------------------------------------------------------
#  Domain logic (real work happens in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_country_ids_by_type,
    sites_built_for_country,
    total_sites_for_countries,
    list_regions,
    get_countries_in_region,
    is_country_domestic,
)

# ---------------------------------------------------------------------------
#  Try to import the decorator from smolagents.  Fallback to a no-op decorator
#  so that the rest of this module still imports in environments where
#  *smolagents* is unavailable (e.g. certain CI pipelines).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except Exception:  # pragma: no cover – safety net

    def _make_tool(func=None, **_kwargs):  # type: ignore
        """Minimal stub that mimics the behaviour of the real decorator.

        If *smolagents* is not installed the agent cannot run anyway, but we
        still want the import machinery to succeed so that static analysis and
        unit-tests that import this module don’t explode.
        """

        if func is None:
            # Used with arguments: @_make_tool(name="…")
            def _decorator(f):
                return f

            return _decorator
        # Used without arguments: @_make_tool
        return func

# ---------------------------------------------------------------------------
#  Wrapper functions – each corresponds 1-to-1 with the underlying helper.
#  The exhaustive doc-strings are required so that *smolagents* can build
#  proper JSON schemas for the parameters.
# ---------------------------------------------------------------------------


@_make_tool
def get_country_ids_by_type_tool(domestic_type: str) -> List[int]:
    """Return IDs of countries classified as *domestic* or *international*.

    Args:
        domestic_type: Either the string ``"domestic"`` (United States) or
            ``"international"`` (all non-US countries).  Comparison is
            case-insensitive.

    Returns:
        A list of integer country IDs sorted in ascending order.
    """

    return get_country_ids_by_type(domestic_type)


@_make_tool
def sites_built_for_country_tool(year: int, country_id: int) -> int:
    """Number of new communications sites for a specific (year, country).

    Args:
        year: Calendar year of interest (e.g. ``2010``).
        country_id: Numeric identifier of the country.

    Returns:
        Integer count of sites acquired or constructed in that year for the
        supplied country.
    """

    return sites_built_for_country(year, country_id)


@_make_tool
def total_sites_for_countries_tool(year: int, country_ids: List[int]) -> int:
    """Aggregate site counts across multiple countries for a single year.

    Args:
        year: Year to aggregate for (e.g. ``2010``).
        country_ids: List of country IDs to include in the sum.

    Returns:
        Total number of new sites for all supplied countries during *year*.
    """

    return total_sites_for_countries(year, country_ids)


@_make_tool
def list_regions_tool() -> List[str]:
    """List all geographic regions available in the database.

    Returns:
        Alphabetically sorted list of region names.
    """

    return list_regions()


@_make_tool
def get_countries_in_region_tool(region_name: str) -> List[str]:
    """Return country names that belong to a given region.

    Args:
        region_name: Name of the region (case-insensitive) – e.g. ``"Asia"``.

    Returns:
        A list of country names contained in *region_name*.
    """

    return get_countries_in_region(region_name)


@_make_tool
def is_country_domestic_tool(country_name: str) -> bool:
    """Check whether the specified country is the company’s domestic market.

    Args:
        country_name: Country name (case-insensitive).

    Returns:
        ``True`` if the country is domestic (United States), ``False`` otherwise.
    """

    return is_country_domestic(country_name)

# ---------------------------------------------------------------------------
#  The list that agent_runner.py expects
# ---------------------------------------------------------------------------
TOOLS = [
    get_country_ids_by_type_tool,
    sites_built_for_country_tool,
    total_sites_for_countries_tool,
    list_regions_tool,
    get_countries_in_region_tool,
    is_country_domestic_tool,
]