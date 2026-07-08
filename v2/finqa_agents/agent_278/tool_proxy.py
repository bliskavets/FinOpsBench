from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the low-level finance-database helpers from *tools_augmented.py* as
HuggingFace **smolagents** tools.  The *agent_runner.py* script simply does:

    from tool_proxy import TOOLS

so we just need to make sure that

1. every tool function is decorated with ``@_make_tool``; and
2. each tool has a docstring that satisfies *smolagents*’ docstring-parser
   (i.e. every argument present in the signature is documented in an ``Args``
   section).
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_countries_with_data_for_year,
    get_cross_border_amount,
    get_kpi_value,
    compute_total_consolidated_assets,
    list_available_years,
    get_tier1_ratio,
)

###############################################################################
# Core wrappers – these are the functions the LLM agent can call.             #
###############################################################################


@_make_tool
def get_countries_with_data_for_year_tool(year: int) -> List[str]:
    """Return all country names that have cross-border data for *year*.

    Args:
        year (int): Fiscal year, e.g. ``2006``.

    Returns:
        List[str]: Alphabetically-sorted list of lowercase country names.
    """

    return get_countries_with_data_for_year(year)


@_make_tool
def get_cross_border_amount_tool(country: str, year: int) -> float:
    """Return the cross-border outstanding amount for a *country* and *year*.

    Args:
        country (str): Country name (case-insensitive).
        year (int): Fiscal year, e.g. ``2006``.

    Returns:
        float: Amount in *millions* of USD.
    """

    return get_cross_border_amount(country, year)


@_make_tool
def get_kpi_value_tool(year: int, category: str, name: str) -> float:
    """Retrieve a numeric KPI from the finance database.

    Args:
        year (int): Fiscal year.
        category (str): KPI category, e.g. ``"cross_border"``.
        name (str): KPI name within the category, e.g. ``"pct_of_total_assets"``.

    Returns:
        float: KPI value.
    """

    return get_kpi_value(year, category, name)


@_make_tool
def compute_total_consolidated_assets_tool(
    cross_border_millions: float, percentage_of_total: float
) -> float:
    """Compute total consolidated assets from a cross-border amount and its share.

    Args:
        cross_border_millions (float): Cross-border outstandings in millions.
        percentage_of_total (float): Share of total assets in percent (e.g. ``9``).

    Returns:
        float: Total consolidated assets (same monetary units as *cross_border_millions*).
    """

    return compute_total_consolidated_assets(cross_border_millions, percentage_of_total)


###############################################################################
# Supplementary / decoy wrappers – not essential for the main answer.         #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the finance database.

    Args:
        None

    Returns:
        List[int]: Sorted list of available fiscal years.
    """

    return list_available_years()


@_make_tool
def get_tier1_ratio_tool(year: int) -> float:
    """Return the Tier-1 capital ratio for the specified fiscal year.

    Args:
        year (int): Fiscal year for which to obtain the Tier-1 ratio, e.g. ``2006``.

    Returns:
        float: Tier-1 capital ratio expressed as a percentage.
    """

    return get_tier1_ratio(year)


###############################################################################
# Public catalogue – imported by *agent_runner.py*                            #
###############################################################################

TOOLS = [
    get_countries_with_data_for_year_tool,
    get_cross_border_amount_tool,
    get_kpi_value_tool,
    compute_total_consolidated_assets_tool,
    list_available_years_tool,  # decoy
    get_tier1_ratio_tool,       # decoy
]
