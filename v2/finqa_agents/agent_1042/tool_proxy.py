from __future__ import annotations

"""tool_proxy.py – smolagents compatible wrappers around tools_augmented.py

This module exposes the exact same helper functions that live in
`tools_augmented.py`, but re-wrapped with the `@_make_tool` decorator from
`smolagents`.  The decorator converts plain Python callables into Tool objects
that an LLM-powered `ToolCallingAgent` can invoke.

The agent_runner.py script simply imports the list `TOOLS` defined below and
feeds it to the agent – so make sure every tool that might be referenced in
the system-prompt is present here.
"""

from typing import List, Tuple

from tools_augmented import (
    list_all_companies,
    get_company_id_by_name,
    get_primary_network_id,
    get_total_route_miles,
    get_owned_route_miles,
    list_networks_for_company,
    get_random_stats_snapshot,
)

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Core tools referenced in the system-prompt
# ---------------------------------------------------------------------------


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return the legal names of *all* companies in the synthetic database.

    Returns:
        List[str]: Every company name, sorted alphabetically.
    """

    return list_all_companies()


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:
    """Translate a company’s *name* into its numeric ``company_id``.

    Args:
        company_name (str): Exact company name as stored in the DB (case-sensitive).

    Returns:
        int: Internal identifier for the company.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def get_primary_network_id_tool(company_id: int) -> int:
    """Return the *primary* rail-network identifier for a company.

    Args:
        company_id (int): Numeric id obtained from ``get_company_id_by_name``.

    Returns:
        int: The first (primary) ``network_id`` recorded for the company.
    """

    return get_primary_network_id(company_id)


@_make_tool
def get_total_route_miles_tool(network_id: int, fiscal_year: int) -> int:
    """Fetch **total** route-miles for a given network and fiscal year.

    Args:
        network_id (int): Rail network identifier.
        fiscal_year (int): Four-digit fiscal year (e.g. 2017).

    Returns:
        int: Total route miles (owned + trackage rights).
    """

    return get_total_route_miles(network_id, fiscal_year)


@_make_tool
def get_owned_route_miles_tool(network_id: int, fiscal_year: int) -> int:
    """Fetch **owned** route-miles for a given network and fiscal year.

    Args:
        network_id (int): Rail network identifier.
        fiscal_year (int): Four-digit fiscal year (e.g. 2017).

    Returns:
        int: Route miles *owned* outright by the company.
    """

    return get_owned_route_miles(network_id, fiscal_year)

# ---------------------------------------------------------------------------
# Additional / optional tools (listed in the system prompt for completeness)
# ---------------------------------------------------------------------------


@_make_tool
def list_networks_for_company_tool(company_id: int) -> List[int]:
    """List *all* rail-network ids belonging to a company.

    Args:
        company_id (int): Numeric id of the target company.

    Returns:
        List[int]: Every ``network_id`` associated with the company.
    """

    return list_networks_for_company(company_id)


@_make_tool
def get_random_stats_snapshot_tool(year: int) -> Tuple[str, int, int]:
    """Return one random statistics snapshot for the specified fiscal year.

    Args:
        year (int): Fiscal year to sample (e.g. 2017).

    Returns:
        Tuple[str, int, int]: ``(company_name, total_route_miles, owned_route_miles)``.
    """

    return get_random_stats_snapshot(year)


# ---------------------------------------------------------------------------
# Public registry consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_companies_tool,
    get_company_id_by_name_tool,
    get_primary_network_id_tool,
    get_total_route_miles_tool,
    get_owned_route_miles_tool,
    # supplementary / decoy tools
    list_networks_for_company_tool,
    get_random_stats_snapshot_tool,
]
