from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Public *bridge* module that exposes the domain helpers from
`tools_augmented.py` as smolagents-compatible tools so that
`agent_runner.py` can import a single `TOOLS` list and stay agnostic of the
underlying implementation details.

The wrappers below do **not** add any business logic – they merely adapt the
function signatures / doc-strings to the conventions expected by the
`@tool` decorator shipped with the `smolagents` package.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    compute_outstanding_shares,
    compute_total_share_supply_including_preferred,
    get_closing_price,
    get_holder_count_by_type,
    get_registered_holder_count,
    get_share_quantity_by_category,
    list_share_categories,
)

###############################################################################
# Primary (task-critical) tools                                                #
###############################################################################


@_make_tool
def get_share_quantity_by_category_tool(date: str, category: str) -> int:
    """Return the number of *category* shares that exist on *date*.

    Args:
        date: ISO-8601 calendar date (e.g. "2016-02-19").
        category: Share category string such as "issued", "treasury", "preferred_A", etc.

    Returns:
        Quantity of shares belonging to *category* on *date*.
    """

    return get_share_quantity_by_category(date, category)


@_make_tool
def compute_outstanding_shares_tool(date: str) -> int:
    """Return common shares outstanding for *date* (issued − treasury).

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD).

    Returns:
        Number of common shares outstanding on *date*.
    """

    return compute_outstanding_shares(date)


@_make_tool
def get_registered_holder_count_tool(date: str) -> int:
    """Return the number of *registered* holders recorded on *date*.

    Args:
        date: ISO-8601 calendar date (YYYY-MM-DD).

    Returns:
        Count of registered shareholders on *date*.
    """

    return get_registered_holder_count(date)

###############################################################################
# Supplementary / distraction tools – not necessary for the optimal solution #
###############################################################################


@_make_tool
def list_share_categories_tool(date: str) -> List[str]:
    """List every share category that exists on *date*.

    Args:
        date: Calendar date in ISO format.

    Returns:
        Sorted list of share-category identifiers present on *date*.
    """

    return list_share_categories(date)


@_make_tool
def get_holder_count_by_type_tool(date: str, holder_type: str) -> int:
    """Return the number of *holder_type* holders on *date*.

    Args:
        date: ISO-8601 date (YYYY-MM-DD).
        holder_type: Holder classification, e.g. "registered", "street".

    Returns:
        Count of holders of the specified type.
    """

    return get_holder_count_by_type(date, holder_type)


@_make_tool
def get_closing_price_tool(date: str) -> float:
    """Return the closing stock price (USD) for *date*.

    Args:
        date: ISO-8601 calendar date.

    Returns:
        Closing price on *date* (USD).
    """

    return get_closing_price(date)


@_make_tool
def compute_total_share_supply_including_preferred_tool(date: str) -> int:
    """Return total share supply (issued + treasury + preferred) for *date*.

    Args:
        date: ISO-8601 calendar date.

    Returns:
        Aggregate number of all share classes on *date*.
    """

    return compute_total_share_supply_including_preferred(date)

###############################################################################
# Public list consumed by agent_runner.py                                     #
###############################################################################

TOOLS = [
    get_share_quantity_by_category_tool,
    compute_outstanding_shares_tool,
    get_registered_holder_count_tool,
    list_share_categories_tool,
    get_holder_count_by_type_tool,
    get_closing_price_tool,
    compute_total_share_supply_including_preferred_tool,
]
