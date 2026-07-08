from __future__ import annotations

"""Tool-proxy layer that exposes the low-level helpers in *tools_augmented.py*
through HuggingFace **smolagents** @_make_tool decorator so they can be
invoked by an LLM agent.

The public contract of this module is the list ``TOOLS`` that *agent_runner.py*
imports and passes to the ``ToolCallingAgent``.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# -----------------------------------------------------------------------------
# Low-level domain helpers (DB queries, etc.)
# -----------------------------------------------------------------------------
from tools_augmented import (
    get_acquisition_details,
    get_asset_amount_millions,
    get_company_id,
    list_asset_categories,
    list_asset_names_for_company_category,
    list_companies,
    search_company,
)

###############################################################################
# Wrapper functions – each decorated so the LLM can discover & call them      #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the synthetic database.

    Returns:
        A list of company names sorted alphabetically.
    """

    return list_companies()


@_make_tool
def search_company_tool(keyword: str) -> List[str]:
    """Search the *companies* table for names containing ``keyword``.

    Args:
        keyword: Case-insensitive substring to look for.

    Returns:
        A list of matching company names (alphabetical order). Empty if none.
    """

    return search_company(keyword)


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric ID for ``company_name``.

    Args:
        company_name: Exact company name as stored in the DB.

    Returns:
        Integer primary-key ID of the company.
    """

    return get_company_id(company_name)


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """List the canonical asset category names present in the database.

    Returns:
        List of category names such as ``current_asset`` or ``liability``.
    """

    return list_asset_categories()


@_make_tool
def list_asset_names_for_company_category_tool(company_id: int, category_name: str) -> List[str]:
    """Retrieve asset names for a given company and category.

    Args:
        company_id: Numeric company ID (see ``get_company_id_tool``).
        category_name: Category name (e.g. ``current_asset``).

    Returns:
        Alphabetically-sorted list of asset names.
    """

    return list_asset_names_for_company_category(company_id, category_name)


@_make_tool
def get_asset_amount_millions_tool(company_id: int, asset_name: str) -> float:
    """Return the amount, in millions of USD, for the specified asset.

    Args:
        company_id: Numeric company ID that owns the asset.
        asset_name: Exact asset name (case-insensitive).

    Returns:
        Numeric value (float) in **millions** of USD. Liabilities negative.
    """

    return get_asset_amount_millions(company_id, asset_name)


@_make_tool
def get_acquisition_details_tool(acquiring_company: str, target_company: str) -> Dict[str, Any]:
    """Fetch acquisition information between two companies.

    Args:
        acquiring_company: Name of the acquiring company.
        target_company: Name of the company that was acquired.

    Returns:
        Dict with keys ``acquisition_date`` (ISO string) and
        ``total_value_millions`` (float).
    """

    return get_acquisition_details(acquiring_company, target_company)


# -----------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# -----------------------------------------------------------------------------
TOOLS = [
    list_companies_tool,
    search_company_tool,
    get_company_id_tool,
    list_asset_categories_tool,
    list_asset_names_for_company_category_tool,
    get_asset_amount_millions_tool,
    get_acquisition_details_tool,  # included as "decoy" like in agent.py
]
