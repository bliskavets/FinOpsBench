from __future__ import annotations

"""tool_proxy.py
Adapter layer that wraps the helper functions from ``tools_augmented.py`` with
`@tool` so that HuggingFace's *smolagents* library can discover and invoke
them.  The only public symbol that *agent_runner.py* cares about is ``TOOLS`` –
a list containing every decorated function (i.e. the tools available to the
agent).
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_obligation_names,
    find_obligation_ids_by_name,
    get_obligation_name,
    get_category_of_obligation,
    list_obligations_in_category,
    list_period_labels,
    get_amount_for_period,
    get_total_amount_for_obligation,
    get_all_obligation_ids,
    compute_sum_of_totals,
    get_aggregate_total_contractual_obligations,
)

###############################################################################
# Core callable tools – thin wrappers around the helpers above
###############################################################################


@_make_tool
def list_all_obligation_names_tool() -> List[str]:
    """Return all obligation names sorted alphabetically.

    Returns:
        A list of obligation names (strings) in ascending alphabetical order.
    """

    return list_all_obligation_names()


@_make_tool
def find_obligation_ids_by_name_tool(fragment: str) -> List[int]:
    """Find obligation rows whose *name* contains the supplied text fragment.

    Args:
        fragment: Case-insensitive substring to look for in obligation names.

    Returns:
        A list of integer *obligation_id* values whose names include the
        fragment.  The list is sorted by id in ascending order.
    """

    return find_obligation_ids_by_name(fragment)


@_make_tool
def get_obligation_name_tool(obligation_id: int) -> Optional[str]:
    """Return the human-readable name for an obligation id.

    Args:
        obligation_id: Internal numeric identifier of the obligation.

    Returns:
        The obligation name as a string, or *None* if the id does not exist.
    """

    return get_obligation_name(obligation_id)


@_make_tool
def get_category_of_obligation_tool(obligation_id: int) -> Optional[str]:
    """Return the *category* (e.g. "debt", "tax") for an obligation.

    Args:
        obligation_id: Internal numeric identifier of the obligation.

    Returns:
        Category name as a string, or *None* if the id does not exist.
    """

    return get_category_of_obligation(obligation_id)


@_make_tool
def list_obligations_in_category_tool(category_name: str) -> List[int]:
    """List all obligation ids that belong to the specified category.

    Args:
        category_name: Category to filter by (case-insensitive).

    Returns:
        A list of integer *obligation_id* values belonging to the category.
    """

    return list_obligations_in_category(category_name)


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return the canonical period labels stored in the database.

    Returns:
        A list of strings such as ["total", "lt_1y", "btw_1_3y", …].
    """

    return list_period_labels()


@_make_tool
def get_amount_for_period_tool(obligation_id: int, period_label: str) -> Optional[float]:
    """Return the monetary *amount* for the given period & obligation.

    Args:
        obligation_id: Numeric id of the obligation row.
        period_label: Time-bucket label (e.g., "total", "btw_3_5y").

    Returns:
        Amount in **millions of USD** for the specified period, or *None* if
        the pair does not exist.
    """

    return get_amount_for_period(obligation_id, period_label)


@_make_tool
def get_total_amount_for_obligation_tool(obligation_id: int) -> Optional[float]:
    """Return the *total* contractual amount for an obligation.

    Args:
        obligation_id: Numeric id of the obligation row.

    Returns:
        Total amount (millions of USD) or *None* if the id is invalid.
    """

    return get_total_amount_for_obligation(obligation_id)


@_make_tool
def get_all_obligation_ids_tool() -> List[int]:
    """Return every obligation id present in the database.

    Returns:
        A list of integer *obligation_id* values (unordered).
    """

    return get_all_obligation_ids()


@_make_tool
def compute_sum_of_totals_tool(obligation_ids: List[int]) -> float:  # fixed: List not Sequence
    """Compute the arithmetic sum of *total* amounts for the supplied ids.

    Args:
        obligation_ids: List of integer obligation ids to aggregate.

    Returns:
        Sum of their *total* amounts (millions of USD).  If the list is empty
        the function returns 0.0.
    """

    return compute_sum_of_totals(obligation_ids)


@_make_tool
def get_aggregate_total_contractual_obligations_tool() -> float:
    """Return the grand total contractual obligations amount.

    Returns:
        Aggregate total across all obligations (millions of USD).
    """

    return get_aggregate_total_contractual_obligations()


###############################################################################
# Registry – list of all tools that the agent may call
###############################################################################

TOOLS = [
    list_all_obligation_names_tool,
    find_obligation_ids_by_name_tool,
    get_obligation_name_tool,
    get_category_of_obligation_tool,
    list_obligations_in_category_tool,
    list_period_labels_tool,
    get_amount_for_period_tool,
    get_total_amount_for_obligation_tool,
    get_all_obligation_ids_tool,
    compute_sum_of_totals_tool,
    get_aggregate_total_contractual_obligations_tool,
]
