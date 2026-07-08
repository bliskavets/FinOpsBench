from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented.py`` as *smolagents*
compatible tools so they can be consumed by the generic ``agent_runner.py``
script supplied by the user.

The public symbol expected by ``agent_runner.py`` is ``TOOLS`` – a list of the
wrapped (decorated) callables.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_asset_id,
    list_assets_with_impairments,
    get_impairment_amount,
    get_total_impairments,
    get_assets_in_segment,
    get_impairment_years_for_asset,
)

###############################################################################
# Wrapper functions – identical signatures, just decorated for *smolagents*  #
###############################################################################


@_make_tool
def find_asset_id_tool(asset_name: str) -> int:  # noqa: D401 – simple wrapper
    """Return the internal numeric identifier for *asset_name*.

    Args:
        asset_name: Exact asset name as stored in the database (case-sensitive).

    Returns:
        The unique integer ID of the asset, or **-1** when the asset is not
        present in the database.
    """

    return find_asset_id(asset_name)


@_make_tool
def list_assets_with_impairments_tool(fiscal_year: int) -> List[str]:
    """List every asset that recorded any impairment in *fiscal_year*.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., ``2010``).

    Returns:
        A list of asset names (``str``) that booked at least one impairment in
        the specified year.
    """

    return list_assets_with_impairments(fiscal_year)


@_make_tool
def get_impairment_amount_tool(
    asset_name: str,
    fiscal_year: int,
    impairment_type: Optional[str] = None,
) -> float:
    """Return the impairment amount (in millions USD) for a single asset & year.

    Args:
        asset_name: Name of the asset whose impairment is requested.
        fiscal_year: Four-digit fiscal year (e.g., ``2010``).
        impairment_type: Optional filter for the impairment type (e.g.,
            ``"Asset"``, ``"Goodwill"``).  When *None*, amounts across *all*
            impairment types are summed.

    Returns:
        Impairment amount in **millions of USD**.  Returns ``0.0`` if the asset
        had no impairment in the specified year.
    """

    return get_impairment_amount(asset_name, fiscal_year, impairment_type)


@_make_tool
def get_total_impairments_tool(
    fiscal_year: int,
    impairment_type: Optional[str] = None,
) -> float:
    """Return the company-wide total impairments for *fiscal_year*.

    Args:
        fiscal_year: Four-digit fiscal year for which to aggregate impairments.
        impairment_type: Optional impairment-type filter.  When ``None`` the sum
            across all types is returned.

    Returns:
        Total impairment amount (millions USD) recognised in the requested
        fiscal year.
    """

    return get_total_impairments(fiscal_year, impairment_type)


@_make_tool
def get_assets_in_segment_tool(segment_name: str) -> List[str]:
    """Return all assets that belong to the business *segment_name*.

    Args:
        segment_name: Name of the segment exactly as stored in the database.

    Returns:
        A list of asset names (``str``) that are mapped to the given segment.
    """

    return get_assets_in_segment(segment_name)


@_make_tool
def get_impairment_years_for_asset_tool(asset_name: str) -> List[int]:
    """Return each fiscal year in which *asset_name* recorded impairments.

    Args:
        asset_name: Name of the asset whose impairment history is requested.

    Returns:
        A sorted list of four-digit fiscal years (``int``) during which the
        asset booked any impairment.
    """

    return get_impairment_years_for_asset(asset_name)


###############################################################################
# Public list imported by agent_runner.py                                    #
###############################################################################

TOOLS = [
    find_asset_id_tool,
    list_assets_with_impairments_tool,
    get_impairment_amount_tool,
    get_total_impairments_tool,
    get_assets_in_segment_tool,          # optional helper / distractor
    get_impairment_years_for_asset_tool, # optional helper / distractor
]
