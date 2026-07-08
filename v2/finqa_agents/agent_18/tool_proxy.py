from __future__ import annotations

"""tool_proxy.py

This file exposes the *exact* set of callable tools that user-authored agents
are expected to use inside the synthetic environment.  Each raw helper from
``tools_augmented.py`` is wrapped with the ``@smolagents.tools.tool`` decorator
so that the *smolagents* runtime can discover its signature & docstring.

The list of exported tool objects is provided via the public **TOOLS**
variable.  `agent_runner.py` simply does:

    from tool_proxy import TOOLS

and passes this list straight to ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_regions,
    count_region_facilities,
    compute_percentage,
    list_legal_case_statuses,
    count_legal_cases,
)

###############################################################################
# Core – task-relevant tools
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return an alphabetically sorted list of region names present in the DB."""

    return list_regions()


@_make_tool
def count_region_facilities_tool(region: str, year: int, ownership: str) -> int:
    """Count facilities located in *region* that have the given *ownership* in *year*.

    Args:
        region:    Region name exactly as returned by ``list_regions()``.
        year:      Snapshot year (e.g. ``2017``).
        ownership: Either ``"Owned"`` or ``"Leased"`` (case-insensitive).

    Returns:
        The integer count of facilities matching the criteria.
    """

    return count_region_facilities(region, year=year, ownership=ownership)


@_make_tool
def compute_percentage_tool(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Format *numerator/denominator* as a percentage string.

    Args:
        numerator:   Part value.
        denominator: Whole value (must be non-zero).
        decimals:    Number of decimal places to round to (default **2**).

    Returns:
        Percentage string such as ``"3.61%"``.
    """

    return compute_percentage(numerator, denominator, decimals=decimals)

###############################################################################
# Auxiliary / distraction tools – not required for the optimal reasoning path
###############################################################################


@_make_tool
def list_legal_case_statuses_tool() -> List[str]:
    """Return the distinct legal-case status categories present in the DB."""

    return list_legal_case_statuses()


@_make_tool
def count_legal_cases_tool(region: str, status: Optional[str] = None) -> int:
    """Count legal cases in *region*, optionally filtered by *status*.

    Args:
        region: Region name as returned by ``list_regions()``.
        status: Specific case status to filter on (e.g. ``"Open"``).  If
                **None**, all statuses are included.

    Returns:
        Integer count of matching legal cases.
    """

    return count_legal_cases(region, status=status)

###############################################################################
# Public export – the list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_regions_tool,
    count_region_facilities_tool,
    compute_percentage_tool,
    list_legal_case_statuses_tool,  # noise / distraction
    count_legal_cases_tool,         # noise / distraction
]
