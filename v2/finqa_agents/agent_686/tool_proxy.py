from __future__ import annotations

"""tool_proxy.py

This module exposes the *exact* same high-level helper functions that live in
`tools_augmented.py`, but re-packaged as **smolagents** tools so that
`agent_runner.py` can import them via the public `TOOLS` list.

Every callable is wrapped with the `@tool` decorator provided by
`smolagents.tools`, allowing an LLM agent to discover each function’s JSON
schema automatically at run-time.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying domain helpers                                       
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_closed_acquisitions,
    get_acquisition_id,
    list_allocation_line_items,
    get_line_item_amount,
    filter_line_items_by_category,
    list_line_item_categories,
    get_random_acquisition_summary,
    calculate_percentage,
)

###############################################################################
# Wrapper functions – one per helper                                         #
###############################################################################

@_make_tool
def list_all_closed_acquisitions_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return all *closed* acquisitions in the synthetic finance database.

    Each element in the returned list is a dictionary with the keys
    `id`, `acquirer`, `target`, and `announcement_date` (ISO-formatted).
    """
    return list_all_closed_acquisitions()


@_make_tool
def get_acquisition_id_tool(acquirer_name: str, target_name: str) -> int:  # noqa: D401
    """Return the unique `id` associated with a given acquisition.

    Args:
        acquirer_name: Name of the acquiring entity (case-insensitive).
        target_name:   Name of the target entity (case-insensitive).
    """
    return get_acquisition_id(acquirer_name, target_name)


@_make_tool
def list_allocation_line_items_tool(acquisition_id: int) -> Dict[str, float]:  # noqa: D401
    """Return *every* purchase-price allocation line item for an acquisition.

    Args:
        acquisition_id: The numeric id previously obtained via
            `get_acquisition_id_tool` or `list_all_closed_acquisitions_tool`.
    """
    return list_allocation_line_items(acquisition_id)


@_make_tool
def get_line_item_amount_tool(acquisition_id: int, line_item_key: str) -> float:  # noqa: D401
    """Fetch the numeric value tied to a specific line-item label.

    Args:
        acquisition_id: The acquisition id.
        line_item_key:  The label of the desired line item (e.g. "goodwill").
    Returns:
        The amount expressed in *thousands* of US dollars.
    """
    return get_line_item_amount(acquisition_id, line_item_key)


@_make_tool
def filter_line_items_by_category_tool(acquisition_id: int, category: str) -> Dict[str, float]:  # noqa: D401
    """Return allocation line-items that belong to a particular *category*.

    Args:
        acquisition_id: Acquisition identifier.
        category:       Category name such as "intangible_assets" or "liabilities".
    """
    return filter_line_items_by_category(acquisition_id, category)


@_make_tool
def list_line_item_categories_tool() -> List[str]:  # noqa: D401
    """Return the distinct set of line-item categories available in the DB."""
    return list_line_item_categories()


@_make_tool
def get_random_acquisition_summary_tool() -> Dict[str, Any]:  # noqa: D401
    """Return summary information for a randomly selected acquisition.

    Mostly a distractor tool – provided for completeness.
    """
    return get_random_acquisition_summary()


@_make_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to_int: bool = True) -> str:  # noqa: D401
    """Compute *numerator* as a percentage of *denominator*.

    Args:
        numerator:     The part value.
        denominator:   The whole value.
        round_to_int:  If True (default), round to the nearest whole percent.
    Returns:
        Percentage string (e.g., "37%" or "37.25%").
    """
    return calculate_percentage(numerator, denominator, round_to_int)


# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`                                   
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_closed_acquisitions_tool,
    get_acquisition_id_tool,
    list_allocation_line_items_tool,
    get_line_item_amount_tool,
    filter_line_items_by_category_tool,
    list_line_item_categories_tool,
    get_random_acquisition_summary_tool,
    calculate_percentage_tool,
]
