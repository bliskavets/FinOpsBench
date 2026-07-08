from __future__ import annotations

"""
tool_proxy.py
=============
Expose the helper functions in *tools_augmented.py* as LLM-callable
`smo​lagents` tools.

The only responsibility of this file is to wrap each helper with the
`@_make_tool` decorator **and** to provide doc-strings that satisfy the
`smo​lagents` JSON-schema extractor (every argument must be documented in an
"Args:" section and a "Returns:" section must exist).

The list named ``TOOLS`` is what `agent_runner.py` imports and feeds to the
``ToolCallingAgent``.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    filter_asset_ids_by_region,
    find_asset_ids_by_name_keywords,
    get_asset_category,
    get_company_interest_percentage,
    get_locations_for_asset,
    list_company_asset_ids,
    list_ownership_records,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def find_asset_ids_by_name_keywords_tool(keywords: List[str]) -> List[int]:
    """Locate asset IDs whose *asset_name* contains **every** supplied keyword.

    Args:
        keywords: A list of words or phrases (case-insensitive).  An asset
            qualifies only if *all* keywords appear somewhere in its
            ``asset_name`` field.

    Returns:
        A list (possibly empty) of integer ``asset_id`` values that satisfy
        the filter.
    """

    return find_asset_ids_by_name_keywords(keywords)


@_make_tool
def filter_asset_ids_by_region_tool(asset_ids: List[int], region_keyword: str) -> List[int]:
    """Reduce an asset-ID list to those situated in a given geographic region.

    Args:
        asset_ids: Candidate ``asset_id`` integers obtained from a prior
            search.
        region_keyword: A case-insensitive substring that must appear in the
            ``region`` column of at least one location row (for example,
            "Fort McMurray").

    Returns:
        A (possibly empty) list of ``asset_id`` integers whose associated
        regions contain ``region_keyword``.
    """

    return filter_asset_ids_by_region(asset_ids, region_keyword)


@_make_tool
def get_locations_for_asset_tool(asset_id: int) -> List[Dict[str, Any]]:
    """Fetch every geographic record tied to an asset.

    Args:
        asset_id: The primary-key ID of the asset whose location rows should
            be returned.

    Returns:
        A list of dictionaries—one per matching row—with the keys
        ``location_id``, ``region``, ``province_state``, and ``country``.
    """

    return get_locations_for_asset(asset_id)


@_make_tool
def get_company_interest_percentage_tool(asset_id: int, company_name: str) -> Optional[int]:
    """Look up *company_name*'s ownership stake in *asset_id*.

    Args:
        asset_id: The asset whose ownership table should be queried.
        company_name: The exact company name to search for (case-insensitive),
            e.g. "Our Corporation".

    Returns:
        The integer percentage (e.g. ``20``) that ``company_name`` owns.  If
        the company does not have a recorded stake, ``None`` is returned.
    """

    return get_company_interest_percentage(asset_id, company_name)


@_make_tool
def list_ownership_records_tool(asset_id: int) -> List[Dict[str, Any]]:
    """Return **all** ownership rows for an asset.

    Args:
        asset_id: ID of the asset whose ownership information should be
            retrieved.

    Returns:
        A list of dictionaries.  Each element contains the fields
        ``ownership_id``, ``company_name``, ``ownership_role``, and
        ``interest_pct``.
    """

    return list_ownership_records(asset_id)


@_make_tool
def list_company_asset_ids_tool(company_name: str) -> List[int]:
    """List every asset in which *company_name* owns a stake.

    Args:
        company_name: The company to search for (case-insensitive).

    Returns:
        A list of integer ``asset_id`` values.  The list is empty if the
        company has no recorded interests.
    """

    return list_company_asset_ids(company_name)


@_make_tool
def get_asset_category_tool(asset_id: int) -> str:
    """Return the category label assigned to an asset.

    Args:
        asset_id: The primary-key ID of the asset.

    Returns:
        The string stored in the ``asset_category`` column, such as "mining",
        "upgrader", or "pipeline".
    """

    return get_asset_category(asset_id)

###############################################################################
# Public list imported by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    find_asset_ids_by_name_keywords_tool,
    filter_asset_ids_by_region_tool,
    get_locations_for_asset_tool,
    get_company_interest_percentage_tool,
    list_ownership_records_tool,
    list_company_asset_ids_tool,
    get_asset_category_tool,
]
