from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Public wrapper that exposes the domain-specific helper functions in
``tools_augmented.py`` as *smolagents* tools so that the generic
``agent_runner.py`` can import and use them.

The ONLY responsibility of this file is to:
1. Import the raw helper functions (which directly talk to the SQLite DB).
2. Wrap each of them with ``@_make_tool`` so *smolagents* can auto-generate a
   JSON schema for function calling.
3. Export a list called ``TOOLS`` that the runner code will feed into the
   ``ToolCallingAgent``.

Nothing in here contains business logic—the heavy lifting is still done by the
underlying helpers in ``tools_augmented.py``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_regions,
    get_amount_by_category_year_region,
    list_years_for_category,
    get_category_id,
    get_total_compensation_for_category_year,
    get_total_compensation_for_year,
)

###############################################################################
# Tool wrappers
###############################################################################


@_make_tool
def list_available_regions_tool() -> List[str]:  # type: ignore[valid-type]
    """Return all geographic regions present in the synthetic database.

    Returns:
        List[str]: Region names, e.g. ``["APAC", "EMEA", "North America"]``.
    """

    return list_available_regions()


@_make_tool
def get_amount_by_category_year_region_tool(category_name: str, year: int, region_name: str) -> int:
    """Return the stock-compensation amount (in millions) for the specified triple.

    Args:
        category_name (str): Compensation category (e.g. ``"rsus"``).
        year (int): Fiscal year (e.g. ``2008``).
        region_name (str): Geographic region (e.g. ``"EMEA"``).

    Returns:
        int: Amount in **millions** of USD.
    """

    return get_amount_by_category_year_region(category_name, year, region_name)


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:  # type: ignore[valid-type]
    """List every fiscal year that contains data for *category_name*.

    Args:
        category_name (str): Compensation category (case-insensitive).

    Returns:
        List[int]: Sorted list like ``[2006, 2007, 2008]``.
    """

    return list_years_for_category(category_name)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal numeric identifier for *category_name*.

    Args:
        category_name (str): Compensation category (e.g. ``"rsus"``).

    Returns:
        int: Database identifier.
    """

    return get_category_id(category_name)


@_make_tool
def get_total_compensation_for_category_year_tool(category_name: str, year: int) -> int:
    """Return the company-wide total for *category_name* in *year*.

    Args:
        category_name (str): Compensation category (e.g. ``"rsus"``).
        year (int): Fiscal year (e.g. ``2008``).

    Returns:
        int: Amount in millions of USD summed across all regions.
    """

    return get_total_compensation_for_category_year(category_name, year)


@_make_tool
def get_total_compensation_for_year_tool(year: int) -> int:
    """Return the total stock-based compensation (all categories, all regions) for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        int: Amount in millions of USD.
    """

    return get_total_compensation_for_year(year)


###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_available_regions_tool,
    get_amount_by_category_year_region_tool,
    list_years_for_category_tool,
    get_category_id_tool,
    get_total_compensation_for_category_year_tool,
    get_total_compensation_for_year_tool,
]
