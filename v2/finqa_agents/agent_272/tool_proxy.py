from __future__ import annotations

"""tool_proxy.py – bridges the raw helper functions in *tools_augmented.py*
with HuggingFace *smolagents* by wrapping every helper in the
`@_make_tool` decorator and exposing them via the TOOLS list expected by
`agent_runner.py`.
"""

from typing import List, Tuple, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented finance toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_acquisitions,
    get_acquisition_id,
    get_total_purchase_allocation,
    get_intangible_breakdown,
    get_allocation_item_amount,
)

###############################################################################
# 1.  Thin wrappers turning plain Python callables into *smolagents* tools
###############################################################################


@_make_tool
def list_all_acquisitions_tool() -> List[Dict[str, Any]]:  # type: ignore[type-var]
    """Return meta-data for every acquisition stored in the database.

    Returns:
        A list where each element is a dict containing the keys
        ``id``, ``acquiring_company``, ``acquiree_company`` and
        ``announce_date``.
    """

    return list_all_acquisitions()


@_make_tool
def get_acquisition_id_tool(acquiring_company: str, acquiree_company: str) -> int:  # noqa: E501
    """Resolve the internal *acquisition_id* for a specific deal.

    Args:
        acquiring_company: Name of the acquirer (case-insensitive).
        acquiree_company: Name of the company being acquired.

    Returns:
        Integer primary key identifying the deal inside the synthetic DB.
    """

    return get_acquisition_id(acquiring_company, acquiree_company)


@_make_tool
def get_total_purchase_allocation_tool(acquisition_id: int) -> int:
    """Return the *total purchase allocation* (in thousands of USD).

    Args:
        acquisition_id: Internal identifier returned by
            ``get_acquisition_id``.
    Returns:
        Total purchase allocation expressed in thousands of dollars.
    """

    return get_total_purchase_allocation(acquisition_id)


@_make_tool
def get_intangible_breakdown_tool(acquisition_id: int) -> List[Tuple[str, int]]:  # noqa: E501
    """Return the detailed breakdown of identifiable intangible assets.

    Args:
        acquisition_id: Internal identifier for the acquisition.
    Returns:
        A list of ``(category, amount)`` tuples, where each ``amount`` is an
        int (thousands of USD).
    """

    return get_intangible_breakdown(acquisition_id)


@_make_tool
def get_allocation_item_amount_tool(acquisition_id: int, description: str) -> int:  # noqa: E501
    """Return the amount of a single purchase-allocation line item.

    Args:
        acquisition_id: Internal identifier of the acquisition.
        description: Exact description of the desired line item
            (case-insensitive, whitespace trimmed).
    Returns:
        Amount (int, thousands of USD) corresponding to the line item.
    """

    return get_allocation_item_amount(acquisition_id, description)

###############################################################################
# 2.  Public registry consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_all_acquisitions_tool,
    get_acquisition_id_tool,
    get_total_purchase_allocation_tool,
    get_intangible_breakdown_tool,
    get_allocation_item_amount_tool,
]