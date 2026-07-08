from __future__ import annotations

"""tool_proxy.py
===================
smolagents expects every callable tool to be decorated with
`smolagents.tools.tool`.  This proxy module simply re-exports the useful
functions contained in *tools_augmented.py* under names that end with
`_tool`, mirroring the interface advertised to the language-model agent in
*agent_system_prompt.txt*.

Nothing in here adds business logic — it is **only** a thin wrapper that
makes the underlying helpers discoverable to the agent-runner via the global
`TOOLS` list.
"""

from typing import List

from tools_augmented import (
    get_acquisition_id,
    get_total_purchase_price,
    list_allocation_categories,
    get_allocation_amount,
    classify_category,
    sum_allocation_for_type,
    calculate_ratio,
    get_random_financial_tip,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapper functions (decorated)
###############################################################################


@_make_tool
def get_acquisition_id_tool(acquirer_name: str, target_name: str) -> int:
    """Return the unique *acquisition_id* for the given acquirer–target pair.

    Args:
        acquirer_name: Name of the acquiring company (e.g., "Synopsys").
        target_name:   Name of the company that was acquired (e.g., "Synplicity").

    Returns:
        Integer identifier that uniquely represents this deal in the database.
    """
    return get_acquisition_id(acquirer_name, target_name)


@_make_tool
def get_total_purchase_price_tool(acquisition_id: int) -> float:
    """Fetch the *total purchase-price consideration* in U.S. dollars.

    Args:
        acquisition_id: Identifier returned by ``get_acquisition_id_tool``.

    Returns:
        Total purchase price (USD).
    """
    return get_total_purchase_price(acquisition_id)


@_make_tool
def list_allocation_categories_tool(acquisition_id: int) -> List[str]:
    """List every purchase-price allocation *category* for the acquisition.

    Args:
        acquisition_id: Deal identifier.

    Returns:
        A list of category names such as "Developed Technology", "Goodwill", etc.
    """
    return list_allocation_categories(acquisition_id)


@_make_tool
def get_allocation_amount_tool(acquisition_id: int, category: str) -> float:
    """Return the dollar amount assigned to *category* for the deal.

    Args:
        acquisition_id: Deal identifier.
        category:       Exact category name to query (case-sensitive).

    Returns:
        Allocation amount in USD.
    """
    return get_allocation_amount(acquisition_id, category)


@_make_tool
def classify_category_tool(category: str) -> str:
    """Classify a category as *intangible*, *tangible*, or *other*.

    Args:
        category: Category label (e.g., "Trade Names").

    Returns:
        One of ``"intangible"``, ``"tangible"``, or ``"other"``.
    """
    return classify_category(category)


@_make_tool
def sum_allocation_for_type_tool(acquisition_id: int, asset_type: str) -> float:
    """Aggregate dollar amounts for every category belonging to *asset_type*.

    Args:
        acquisition_id: Deal identifier.
        asset_type:     One of ``"intangible"``, ``"tangible"``, or ``"other"``.

    Returns:
        Summed allocation amount (USD).
    """
    return sum_allocation_for_type(acquisition_id, asset_type)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``(numerator / denominator) × 100``.

    Args:
        numerator:   Dividend.
        denominator: Divisor (must be non-zero).

    Returns:
        Percentage value *without rounding*.
    """
    return calculate_ratio(numerator, denominator)


@_make_tool
def get_random_financial_tip_tool() -> str:
    """Return a random, generic financial tip (for flavour only)."""

    return get_random_financial_tip()

###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS: List = [
    get_acquisition_id_tool,
    get_total_purchase_price_tool,
    list_allocation_categories_tool,
    get_allocation_amount_tool,
    classify_category_tool,
    sum_allocation_for_type_tool,
    calculate_ratio_tool,
    get_random_financial_tip_tool,
]