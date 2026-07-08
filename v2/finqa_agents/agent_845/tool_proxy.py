from __future__ import annotations

"""tool_proxy.py

Expose the augmented-finance helper functions contained in ``tools_augmented.py``
as *smolagents*-compatible tools.  The ``agent_runner.py`` script simply imports
``TOOLS`` from this module and feeds them into a ``ToolCallingAgent``.
"""

from typing import Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_items_by_category as _list_items_by_category,
    get_amount_for_item_period as _get_amount_for_item_period,
    fetch_category_amounts as _fetch_category_amounts,
    top_positive_variances as _top_positive_variances,
    total_amount_for_category as _total_amount_for_category,
)

###############################################################################
# Wrap raw functions so the agent can *call* them via the LLM tool interface  #
###############################################################################

@_make_tool
def list_items_by_category_tool(category: str) -> List[str]:
    """Return all line-item names that belong to *category*.

    Args:
        category: Category key, e.g. "net_revenue_variance".

    Returns:
        Alphabetically sorted list of item names in that category.
    """
    return _list_items_by_category(category)


@_make_tool
def get_amount_for_item_period_tool(item_name: str, period: str) -> float:
    """Return the numeric amount for ``item_name`` within ``period``.

    Args:
        item_name: Exact line-item name (e.g. "volume/weather").
        period: Comparison period key (e.g. "2011_vs_2010").

    Returns:
        Amount stored in the database for that combination.
    """
    return _get_amount_for_item_period(item_name, period)


@_make_tool
def fetch_category_amounts_tool(period: str, category: str) -> Dict[str, float]:
    """Return a mapping of each item in *category* to its amount in *period*.

    Args:
        period: Comparison period key, e.g. "2011_vs_2010".
        category: Category key, e.g. "net_revenue_variance".

    Returns:
        Dict mapping ``item_name -> amount``.
    """
    return _fetch_category_amounts(period, category)


@_make_tool
def top_positive_variances_tool(period: str, category: str, top_n: int = 3) -> List[Tuple[str, float]]:
    """Return the *top_n* positive variances for *category* within *period*.

    Args:
        period: Comparison period key, e.g. "2011_vs_2010".
        category: Category key.
        top_n: Number of largest positive items to return (default 3).

    Returns:
        List of (item_name, amount) tuples sorted by descending amount.
    """
    return _top_positive_variances(period, category, top_n)


@_make_tool
def total_amount_for_category_tool(period: str, category: str) -> float:
    """Return the aggregated amount for all items in *category* within *period*.

    Args:
        period: Comparison period key, e.g. "2011_vs_2010".
        category: Category key whose items will be summed.

    Returns:
        The summed amount.
    """
    return _total_amount_for_category(period, category)


###############################################################################
# List of tool callables exported for agent_runner.py                         #
###############################################################################

TOOLS = [
    list_items_by_category_tool,
    get_amount_for_item_period_tool,
    fetch_category_amounts_tool,
    top_positive_variances_tool,
    total_amount_for_category_tool,
]