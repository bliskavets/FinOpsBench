from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose thin @_make_tool wrappers around the public helpers found in
``tools_augmented.py`` so that *smolagents* can auto-generate the JSON
schemas it needs at run-time.

IMPORTANT:  The *smolagents* decorator parses the docstring to build the
OpenAI-compatible function description.  Every parameter therefore **must** be
explicitly documented inside an ``Args:`` section; otherwise the decorator
raises a ``DocstringParsingException``.  The earlier version of this file
omitted some argument descriptions – those omissions have now been fixed.
"""

from typing import Any, Dict, List, Optional

from tools_augmented import (
    add_dollar_values,
    aggregate_grant_metrics,
    filter_plan_categories,
    get_metrics_snapshot,
    list_option_grants,
    list_plan_categories,
    multiply,
    round_to_dollars,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core helpers (required to solve the user task)
###############################################################################


@_make_tool
def list_plan_categories_tool() -> List[str]:
    """Return every plan-category name present in the disclosure table.

    Args:
    Returns:
        A list containing the *sorted* plan-category names (strings).
    """

    return list_plan_categories()


@_make_tool
def filter_plan_categories_tool(approved: Optional[int] = None) -> List[str]:
    """Filter plan categories by the shareholder-approval flag.

    Args:
        approved: If ``1`` return only shareholder-approved plans;
                   if ``0`` return only non-approved plans;
                   if ``None`` return categories whose *approved* flag is
                   ``NULL`` – e.g. the aggregated **total** row.
    Returns:
        A *sorted* list of category names that match the filter.
    """

    return filter_plan_categories(approved)


@_make_tool
def get_metrics_snapshot_tool(category: str) -> Dict[str, Any]:
    """Retrieve the (a), (b), (c) disclosure metrics for *category*.

    Args:
        category: Exact plan-category name to query (for example ``"total"``).
    Returns:
        A dict with keys:
            • ``outstanding_shares`` (int)
            • ``weighted_avg_price``   (float)
            • ``remaining_available``  (int)
    """

    return get_metrics_snapshot(category)


@_make_tool
def multiply_tool(shares: int, price: float) -> float:
    """Multiply *shares* × *price* ➜ raw dollar amount.

    Args:
        shares: Number of shares (column a).
        price:  Exercise price per share in USD (column b).
    Returns:
        The unrounded dollar proceeds as a *float*.
    """

    return multiply(shares, price)


@_make_tool
def round_to_dollars_tool(amount: float) -> int:
    """Round a dollar *amount* to the nearest whole dollar.

    Args:
        amount: Dollar value to round.
    Returns:
        Whole-dollar integer obtained via standard Python ``round``.
    """

    return round_to_dollars(amount)

###############################################################################
# Supplementary / distraction helpers – provided for parity with tools layer
###############################################################################


@_make_tool
def list_option_grants_tool(category: str, limit: int = 100) -> List[Dict[str, Any]]:
    """Return up to *limit* individual option-grant lots for *category*.

    Args:
        category: Plan-category name whose grants should be listed.
        limit:    Maximum number of rows to return.
    Returns:
        A list of dicts – each with keys ``grant_date``, ``shares`` and ``price``.
    """

    return list_option_grants(category, limit)


@_make_tool
def aggregate_grant_metrics_tool(category: str) -> Dict[str, Any]:
    """Aggregate *option_grants* rows to compute shares & weighted-average price.

    Args:
        category: Plan-category name to aggregate.
    Returns:
        Dict with keys ``outstanding_shares`` and ``weighted_avg_price``.
    """

    return aggregate_grant_metrics(category)


@_make_tool
def add_dollar_values_tool(amounts: List[float]) -> float:
    """Sum a list of dollar amounts.

    Args:
        amounts: Iterable of floats to add together.
    Returns:
        The arithmetic sum of all values (float).
    """

    return add_dollar_values(amounts)

###############################################################################
# Public export consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_plan_categories_tool,
    filter_plan_categories_tool,
    get_metrics_snapshot_tool,
    multiply_tool,
    round_to_dollars_tool,
    list_option_grants_tool,
    aggregate_grant_metrics_tool,
    add_dollar_values_tool,
]
