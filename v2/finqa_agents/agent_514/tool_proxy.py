from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin shim that exposes the *actual* business-logic functions defined in
`tools_augmented.py` to the smolagents runtime.

smolagents inspects the docstrings of all tool callables to derive a JSON
schema.  Therefore **every** wrapper must contain a *Google-style* docstring
with *Args* and *Returns* sections that mention **all** parameters.  If a
parameter is missing from the docstring, smolagents will raise a
`DocstringParsingException` at import time (which is exactly what happened in
the traceback you saw).

The public contract of this file is the symbol:
    TOOLS – a list containing all wrapped tool callables ready to be passed
            to `ToolCallingAgent`.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool  # decorator used by smolagents

from tools_augmented import (
    get_pud_percentage,
    get_reserve_movements,
    get_reserve_volume,
    get_total_pud,
    list_categories,
    list_regions,
)

###############################################################################
#  Wrappers (add google-style docstrings so smolagents can parse them)        #
###############################################################################


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the list of geographic regions stored in the finance database.

    Returns:
        List[str]: Region names such as ``["US", "Canada", "International"]``.
    """

    return list_regions()


@_make_tool
def list_categories_tool() -> List[str]:
    """Return the reserve *categories* available in the database (e.g. PUD).

    Returns:
        List[str]: Reserve categories like ``["PUD", "PD", "TOTAL"]``.
    """

    return list_categories()


@_make_tool
def get_reserve_volume_tool(year: int, region: str, category: str) -> float:
    """Return the reserve volume (in MMBOE) for a given tuple.

    Args:
        year (int): Fiscal year (e.g., ``2015``).
        region (str): Region name exactly as stored in the DB (e.g., ``"US"``).
        category (str): Reserve category (``"PUD"``, ``"PD"``, or ``"TOTAL"``).

    Returns:
        float: Reserve volume expressed in millions of barrels of oil
            equivalent (MMBOE).
    """

    return get_reserve_volume(year, region, category)


@_make_tool
def get_pud_percentage_tool(year: int) -> float:
    """Return the percentage that PUD reserves represent of TOTAL reserves.

    Args:
        year (int): Fiscal year of interest (e.g., ``2015``).

    Returns:
        float: Percentage value (e.g., ``17.0`` for 17 %).
    """

    return get_pud_percentage(year)


@_make_tool
def get_total_pud_tool(year: int) -> float:
    """Return the company-wide PUD reserve volume for the specified year.

    Args:
        year (int): Fiscal year (e.g., ``2015``).

    Returns:
        float: Consolidated PUD volume in MMBOE.
    """

    return get_total_pud(year)


@_make_tool
def get_reserve_movements_tool(year: int, region: str) -> Dict[str, float]:
    """Return the reconciliation of PUD movements for a region in a year.

    This information is **not necessary** to compute the final answer but is
    exposed to add depth to the toolset.

    Args:
        year (int): Fiscal year (e.g., ``2015``).
        region (str): Region name (e.g., ``"US"``).

    Returns:
        Dict[str, float]: Mapping from movement label (e.g., ``"extensions"``)
            to volume shift.
    """

    return get_reserve_movements(year, region)

###############################################################################
#  Public export                                                              #
###############################################################################

TOOLS = [
    list_regions_tool,
    list_categories_tool,
    get_reserve_volume_tool,
    get_pud_percentage_tool,
    get_total_pud_tool,
    get_reserve_movements_tool,
]
