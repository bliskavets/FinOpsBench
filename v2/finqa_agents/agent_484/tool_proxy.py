from __future__ import annotations

"""
tool_proxy.py
~~~~~~~~~~~~~
Expose the augmented finance-domain helpers contained in *tools_augmented.py*
as smolagents-compatible tools so that `agent_runner.py` can import a single
`TOOLS` list and pass it to the ToolCallingAgent.

Every wrapper below is decorated with `@_make_tool`, which auto-generates the
JSON schema that smolagents needs for function-calling models such as
OpenAI GPT-3.5/4.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    # Location-centric helpers
    find_location_ids_by_city,
    list_purchase_ids_by_location,
    # Purchase-level helpers
    search_purchase_ids_by_description,
    get_purchase_total_price_mn,
    # Category helpers
    find_category_ids_by_keyword,
    get_allocation_for_purchase_and_category,
    list_allocations_for_purchase,
    # Aggregate / distractor helpers
    average_allocation_across_all_purchases,
    sum_allocations_by_group,
)

###############################################################################
# 🛠️  Thin wrappers – each keeps the exact signature of the underlying fn    #
###############################################################################


@_make_tool
def find_location_ids_by_city_tool(city_keyword: str) -> List[int]:
    """Return **location_id** values whose `city` contains the supplied keyword.

    Args:
        city_keyword: Case-insensitive substring to look for (e.g. "houston").

    Returns:
        A list of matching *location_id* integers (possibly empty).
    """

    return find_location_ids_by_city(city_keyword)


@_make_tool
def list_purchase_ids_by_location_tool(location_id: int) -> List[int]:
    """List all *purchase_id* values that reference the given `location_id`.

    Args:
        location_id: A valid `location_id` from the *locations* table.

    Returns:
        A list of purchase identifiers (may be empty).
    """

    return list_purchase_ids_by_location(location_id)


@_make_tool
def search_purchase_ids_by_description_tool(keyword: str) -> List[int]:
    """Search purchase descriptions for `keyword` and return matching IDs.

    Args:
        keyword: Case-insensitive substring to match against `description`.

    Returns:
        List of *purchase_id* integers whose description contains the keyword.
    """

    return search_purchase_ids_by_description(keyword)


@_make_tool
def get_purchase_total_price_mn_tool(purchase_id: int) -> float:
    """Retrieve the *total purchase price* (in millions USD) for a deal.

    Args:
        purchase_id: Identifier of the target purchase record.

    Returns:
        Total price expressed in millions of USD.
    """

    return get_purchase_total_price_mn(purchase_id)


@_make_tool
def find_category_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Return category identifiers whose *name* contains `keyword`.

    Args:
        keyword: Case-insensitive substring (e.g. "in-service real estate").

    Returns:
        List of matching *category_id* integers (possibly empty).
    """

    return find_category_ids_by_keyword(keyword)


@_make_tool
def get_allocation_for_purchase_and_category_tool(purchase_id: int, category_id: int) -> float:
    """Amount allocated (in millions) for a (purchase, category) pair.

    Args:
        purchase_id: The purchase identifier.
        category_id: The allocation category identifier.

    Returns:
        Allocation amount in millions of USD.
    """

    return get_allocation_for_purchase_and_category(purchase_id, category_id)


@_make_tool
def list_allocations_for_purchase_tool(purchase_id: int) -> List[Tuple[str, float]]:
    """List every (category_name, amount) tuple for `purchase_id`.

    Args:
        purchase_id: Identifier of the purchase to inspect.

    Returns:
        List of tuples `(category_name, amount_mn)`.
    """

    return list_allocations_for_purchase(purchase_id)


@_make_tool
def average_allocation_across_all_purchases_tool(category_keyword: str) -> Optional[float]:
    """Average allocation (in millions) for categories matching the keyword.

    Args:
        category_keyword: Case-insensitive substring for category names.

    Returns:
        The average allocation amount, or *None* if no matches exist.
    """

    return average_allocation_across_all_purchases(category_keyword)


@_make_tool
def sum_allocations_by_group_tool(purchase_id: int, category_group: str) -> float:
    """Sum allocations for a given *category_group* within a purchase.

    Args:
        purchase_id: The purchase identifier.
        category_group: The group name (e.g. "tangible", "intangible").

    Returns:
        Total allocation in millions of USD for that group.  Returns 0.0 if no
        rows match.
    """

    return sum_allocations_by_group(purchase_id, category_group)


###############################################################################
# Public export consumed by agent_runner.py                                   #
###############################################################################

TOOLS = [
    find_location_ids_by_city_tool,
    list_purchase_ids_by_location_tool,
    search_purchase_ids_by_description_tool,
    get_purchase_total_price_mn_tool,
    find_category_ids_by_keyword_tool,
    get_allocation_for_purchase_and_category_tool,
    list_allocations_for_purchase_tool,
    average_allocation_across_all_purchases_tool,
    sum_allocations_by_group_tool,
]
