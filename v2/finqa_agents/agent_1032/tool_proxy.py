from __future__ import annotations

"""tool_proxy.py
This module exposes the *domain* helper functions implemented in
``tools_augmented.py`` as *smolagents* compatible tools.  The list `TOOLS`
can be imported by the user’s ``agent_runner.py`` script to obtain a ready-to-
use registry of tool objects.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_tier1_common_components,
    get_capital_component_amount,
    get_ratio,
    get_minimum_regulatory_ratio,
    get_rwa,
    list_available_years,
    get_total_capital_ratio,
)

###############################################################################
# Thin wrappers – each decorated with @_make_tool so that *smolagents* can
# automatically derive a JSON schema from the signature & docstring.
###############################################################################

@_make_tool
def list_tier1_common_components_tool(year: int) -> List[Tuple[str, int]]:  # noqa: D401 – imperative mood is OK
    """Return all Tier-1 Common capital components for the specified *year*.

    Args:
        year (int): Fiscal year to query (e.g., 2013).

    Returns:
        List[Tuple[str, int]]: A list of tuples ``(component_name, amount_mn)``
        where *amount_mn* is expressed in **millions** of USD. Negative values
        indicate deductions.
    """
    return list_tier1_common_components(year)


@_make_tool
def get_capital_component_amount_tool(year: int, component_name: str) -> int:
    """Return the amount (in millions) of a single Tier-1 capital component.

    Args:
        year (int): Fiscal year (e.g., 2013).
        component_name (str): Exact component identifier as stored in the DB
            (for example ``"AOCI_Adjustment"``).

    Returns:
        int: Component amount in **millions** of USD (negative for deductions).
    """
    return get_capital_component_amount(year, component_name)


@_make_tool
def get_ratio_tool(year: int, approach: str, ratio_type: str) -> float:
    """Return a regulatory capital ratio.

    Args:
        year (int): Fiscal year (e.g., 2013).
        approach (str): Regulatory approach label, such as
            ``"Basel3_Standardised"`` or ``"Basel3_Advanced"``.
        ratio_type (str): Ratio type, e.g., ``"Tier1Common"`` or
            ``"TotalCapital"``.

    Returns:
        float: Ratio value expressed in **percent** (e.g., 9.4).
    """
    return get_ratio(year, approach, ratio_type)


@_make_tool
def get_minimum_regulatory_ratio_tool(ratio_type: str) -> float:
    """Return the Basel III “well-capitalised” minimum ratio for *ratio_type*.

    Args:
        ratio_type (str): Ratio type of interest, e.g., ``"Tier1Common"``.

    Returns:
        float: Minimum required ratio expressed in **percent** (e.g., 6.5).
    """
    return get_minimum_regulatory_ratio(ratio_type)


@_make_tool
def get_rwa_tool(year: int, approach: str) -> int:
    """Return risk-weighted assets – provided mainly as a decoy tool.

    Args:
        year (int): Fiscal year (e.g., 2013).
        approach (str): Regulatory approach, such as ``"Basel3_Advanced"``.

    Returns:
        int: Risk-weighted assets in **millions** of USD.
    """
    return get_rwa(year, approach)


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all fiscal years for which capital data exist in the database.

    Returns:
        List[int]: Sorted list of years, ascending.
    """
    return list_available_years()


@_make_tool
def get_total_capital_ratio_tool(year: int, approach: str) -> float:
    """Return the *Total Capital* ratio for the given context (noise tool).

    Args:
        year (int): Fiscal year (e.g., 2013).
        approach (str): Regulatory approach label, e.g., ``"Basel3_Standardised"``.

    Returns:
        float: Total Capital ratio expressed in **percent**.
    """
    return get_total_capital_ratio(year, approach)


###############################################################################
# Public registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_tier1_common_components_tool,
    get_capital_component_amount_tool,
    get_ratio_tool,
    get_minimum_regulatory_ratio_tool,
    get_rwa_tool,
    list_available_years_tool,
    get_total_capital_ratio_tool,
]
