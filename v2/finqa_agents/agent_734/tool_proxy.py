from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the database helper functions defined in
``tools_augmented.py`` as *smolagents* compatible tools.  The
``agent_runner.py`` script simply imports the ``TOOLS`` list provided
below and passes it to a ``smolagents.ToolCallingAgent``.

Each public function is decorated with ``@smolagents.tools.tool`` which
produces the JSON-schema metadata required by the framework at run-time.
The wrapped logic is delegated to the original implementation – no extra
business logic is introduced here.
"""

from typing import List, Dict, Tuple, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_brands,
    list_networks_by_brand,
    get_subscribers_for_year,
    get_total_subscribers_by_brand_for_year,
    list_platforms,
    get_network_platforms,
    get_subscribers_series,
)

###############################################################################
# Core tools (needed for the main task)
###############################################################################


@_make_tool
def list_brands_tool() -> List[str]:
    """Return every brand name stored in the synthetic finance database.

    Returns:
        List[str]: Alphabetically-sorted list of brand names, e.g. ["Discovery", "Eurosport"].
    """

    return list_brands()


@_make_tool
def list_networks_by_brand_tool(brand_name: str) -> List[str]:
    """Return all network names that belong to a specific brand.

    Args:
        brand_name: Exact brand name (case-insensitive).

    Returns:
        List[str]: Network names linked to *brand_name*.
    """

    return list_networks_by_brand(brand_name)


@_make_tool
def get_subscribers_for_year_tool(network_name: str, year: int) -> Optional[int]:
    """Return the subscriber count (in millions) for a network in a given year.

    Args:
        network_name: Exact network name, e.g. "Eurosport 2".
        year: Calendar year, e.g. 2016.

    Returns:
        Optional[int]: Subscriber count in millions or *None* if data is missing.
    """

    return get_subscribers_for_year(network_name, year)


@_make_tool
def get_total_subscribers_by_brand_for_year_tool(brand_name: str, year: int) -> Optional[int]:
    """Aggregate subscribers across all networks of a brand for the specified year.

    Args:
        brand_name: Brand to aggregate (e.g. "Eurosport").
        year: Calendar year.

    Returns:
        Optional[int]: Total subscribers in millions or *None* if unavailable.
    """

    return get_total_subscribers_by_brand_for_year(brand_name, year)


###############################################################################
# Supplementary / distraction tools (not strictly required for the answer)
###############################################################################


@_make_tool
def list_platforms_tool() -> List[str]:
    """List every distribution platform stored in the database (noise helper)."""

    return list_platforms()


@_make_tool
def get_network_platforms_tool(network_name: str) -> List[str]:
    """Return distribution platforms on which the specified network is available.

    Args:
        network_name: Exact network name.

    Returns:
        List[str]: Platform names associated with the network.
    """

    return get_network_platforms(network_name)


@_make_tool
def get_subscribers_series_tool(network_name: str) -> List[Tuple[int, int]]:
    """Return multi-year subscriber history for a network.

    Args:
        network_name: Exact network name.

    Returns:
        List[Tuple[int, int]]: ``(year, subscribers_million)`` pairs sorted by year.
    """

    return get_subscribers_series(network_name)


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_brands_tool,
    list_networks_by_brand_tool,
    get_subscribers_for_year_tool,
    get_total_subscribers_by_brand_for_year_tool,
    list_platforms_tool,         # noise
    get_network_platforms_tool,  # noise
    get_subscribers_series_tool, # noise
]
