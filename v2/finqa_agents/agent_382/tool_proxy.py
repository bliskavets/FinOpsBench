from __future__ import annotations

"""tool_proxy.py

This module exposes the domain-specific functions from *tools_augmented.py*
as *smolagents*-compatible tools.  The list named ``TOOLS`` is imported by
``agent_runner.py`` and therefore **must** contain the wrappers decorated with
``@smolagents.tools.tool``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_acquisition_asset_allocations,
    get_acquisition_jurisdiction,
    is_asset_category_deductible_in_jurisdiction,
    get_currency_to_usd_rate,
    list_company_segments_for_acquisition,
    list_all_acquisitions,
)

###############################################################################
# Primary tools required to solve the PayPros task                            #
###############################################################################


@_make_tool
def list_acquisition_asset_allocations_tool(acquisition_name: str) -> List[Dict]:
    """Return detailed asset allocations for an acquisition.

    Args:
        acquisition_name: Exact name of the acquisition (case-insensitive),
            e.g. "PayPros".

    Returns:
        A list where each element is a dictionary with keys:
            • ``category`` – asset-category name (str)
            • ``amount``   – numeric amount stated in the *original* currency (float)
            • ``currency`` – ISO currency code of the amount (str)
    """

    return list_acquisition_asset_allocations(acquisition_name)


@_make_tool
def get_acquisition_jurisdiction_tool(acquisition_name: str) -> str:
    """Return the jurisdiction (country) of a given acquisition.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).

    Returns:
        The jurisdiction name, e.g. "USA".
    """

    return get_acquisition_jurisdiction(acquisition_name)


@_make_tool
def is_asset_category_deductible_in_jurisdiction_tool(
    category_name: str, jurisdiction_name: str
) -> bool:
    """Check whether an asset category is tax-deductible in a jurisdiction.

    Args:
        category_name: Asset-category name, e.g. "goodwill".
        jurisdiction_name: Jurisdiction / country, e.g. "USA".

    Returns:
        ``True`` if the asset category is deductible for tax purposes in the
        specified jurisdiction, otherwise ``False``.
    """

    return is_asset_category_deductible_in_jurisdiction(category_name, jurisdiction_name)


@_make_tool
def get_currency_to_usd_rate_tool(currency_code: str) -> float:
    """Return the FX rate to convert a currency amount into USD.

    Args:
        currency_code: ISO currency code (e.g. "USD", "BRL").

    Returns:
        Multiplicative rate that converts an amount expressed in the given
        currency to U.S. dollars.
    """

    return get_currency_to_usd_rate(currency_code)


###############################################################################
# Supplementary / informational tools – mostly distraction                    #
###############################################################################


@_make_tool
def list_company_segments_for_acquisition_tool(acquisition_name: str) -> List[str]:
    """Return company-segment names linked to an acquisition.

    Args:
        acquisition_name: Name of the acquisition (case-insensitive).

    Returns:
        A list of segment names associated with the acquisition.
    """

    return list_company_segments_for_acquisition(acquisition_name)


@_make_tool
def list_all_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions stored in the database.

    Returns:
        Alphabetically sorted list of acquisition names.
    """

    return list_all_acquisitions()


###############################################################################
# Exported list consumed by agent_runner.py                                   #
###############################################################################

TOOLS = [
    list_acquisition_asset_allocations_tool,
    get_acquisition_jurisdiction_tool,
    is_asset_category_deductible_in_jurisdiction_tool,
    get_currency_to_usd_rate_tool,
    list_company_segments_for_acquisition_tool,
    list_all_acquisitions_tool,
]
