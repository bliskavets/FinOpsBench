from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the underlying SQLite helper functions as *smolagents* compatible
Tool objects so they can be consumed by ``agent_runner.py``.

Every wrapper is decorated with ``@_make_tool`` which auto-generates the JSON
schema that *smolagents* needs when calling the functions from within an LLM
conversation.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    get_acquisition_info,
    list_assets_for_acquisition,
    list_all_asset_classifications,
    get_total_assets_mil,
    get_assets_total_by_classification,
)

###############################################################################
# Wrapper functions (decorate the raw helpers so the agent can call them)
###############################################################################


@_make_tool  # type: ignore[arg-type]
def get_acquisition_info_tool(company_name: str) -> Optional[Dict[str, Any]]:  # noqa: D401
    """Return basic metadata about a specific acquisition.

    Args:
        company_name: Full legal name of the target company (case-insensitive).

    Returns:
        When the acquisition exists, a dictionary with keys ``id``,
        ``company_name``, ``acquisition_date``, ``segment`` and
        ``purchase_price_mil``.  If *company_name* is not found, ``None`` is
        returned.
    """
    return get_acquisition_info(company_name)


@_make_tool  # type: ignore[arg-type]
def list_assets_for_acquisition_tool(acquisition_id: int) -> List[Dict[str, Any]]:  # noqa: D401
    """List every individual asset line item that belongs to an acquisition.

    Args:
        acquisition_id: Internal primary-key identifier obtained from
            ``get_acquisition_info_tool``.

    Returns:
        A list in which each element is a dictionary containing ``category_name``
        (str), ``classification`` (str) and ``amount_mil`` (float – USD
        millions).
    """
    return list_assets_for_acquisition(acquisition_id)


@_make_tool  # type: ignore[arg-type]
def list_all_asset_classifications_tool() -> List[str]:  # noqa: D401
    """Return the vocabulary of asset *classification* labels used in the DB.

    Returns:
        A list of distinct classification strings such as
        ``"tangible_non_current"`` or ``"intangible"``.
    """
    return list_all_asset_classifications()


@_make_tool  # type: ignore[arg-type]
def get_total_assets_mil_tool(acquisition_id: int) -> float:  # noqa: D401
    """Return the total fair value of *all* assets for an acquisition.

    Args:
        acquisition_id: Internal identifier of the acquisition.

    Returns:
        Aggregate asset amount expressed in USD millions.
    """
    return float(get_total_assets_mil(acquisition_id))


@_make_tool  # type: ignore[arg-type]
def get_assets_total_by_classification_tool(acquisition_id: int, classification: str) -> float:  # noqa: D401,E501
    """Sum asset amounts that share a specific *classification* label.

    Args:
        acquisition_id: Internal identifier of the acquisition.
        classification: Classification label such as ``"tangible_non_current"``.

    Returns:
        The aggregate amount (USD millions) of assets that match the specified
        classification.
    """
    return float(get_assets_total_by_classification(acquisition_id, classification))


###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_acquisition_info_tool,
    list_assets_for_acquisition_tool,
    list_all_asset_classifications_tool,
    get_total_assets_mil_tool,
    get_assets_total_by_classification_tool,
]
