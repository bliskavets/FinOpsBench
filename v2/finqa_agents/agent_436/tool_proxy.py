from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions contained in ``tools_augmented.py`` as *smolagents*
compatible tools so that they can be consumed by *agent_runner.py*.

Every public helper is wrapped with the ``@smolagents.tools.tool`` decorator so
that the LLM can discover the function signature and call the tool during
reasoning.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic – imported from the augmented helper module
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plan_categories,
    get_plan_id_by_category,
    list_available_years,
    fetch_shares,
    fetch_weighted_price,
    compute_plan_dollar_value,
    convert_to_millions,
    get_most_recent_year,
)

###############################################################################
# Wrapper functions – each turned into a tool via @_make_tool                 #
###############################################################################

@_make_tool
def list_plan_categories_tool(approved_only: bool = False) -> List[str]:
    """Return the text names of all equity-compensation plan categories.

    Args:
        approved_only (bool): When *True*, include **only** plans whose
            ``approved_status`` equals ``'approved'``.

    Returns:
        List[str]: A list of plan category strings.
    """

    return list_plan_categories(approved_only)


@_make_tool
def get_plan_id_by_category_tool(category: str) -> Optional[int]:
    """Map a plan *category* string to its internal numeric ``plan_id``.

    Args:
        category (str): Exact textual name of the plan category (case-insensitive).

    Returns:
        Optional[int]: The corresponding ``plan_id`` or ``None`` if not found.
    """

    return get_plan_id_by_category(category)


@_make_tool
def list_available_years_tool(plan_id: int) -> List[int]:
    """List disclosure *years* for which metrics exist for the given ``plan_id``.

    Args:
        plan_id (int): Identifier obtained via ``get_plan_id_by_category``.

    Returns:
        List[int]: Sorted fiscal years.
    """

    return list_available_years(plan_id)


@_make_tool
def fetch_shares_tool(plan_id: int, year: int) -> Optional[int]:
    """Retrieve the *number of shares* (column a) for ``plan_id`` / ``year``.

    Args:
        plan_id (int): Internal plan identifier.
        year (int): Fiscal year (e.g., 2014).

    Returns:
        Optional[int]: Number of shares or ``None`` if unavailable.
    """

    return fetch_shares(plan_id, year)


@_make_tool
def fetch_weighted_price_tool(plan_id: int, year: int) -> Optional[float]:
    """Retrieve the weighted-average *exercise price* (column b).

    Args:
        plan_id (int): Internal plan identifier.
        year (int): Fiscal year (e.g., 2014).

    Returns:
        Optional[float]: Weighted-average price or ``None`` if missing.
    """

    return fetch_weighted_price(plan_id, year)


@_make_tool
def compute_plan_dollar_value_tool(shares: int, weighted_price: float) -> float:
    """Compute total dollar value by multiplying ``shares`` × ``weighted_price``.

    Args:
        shares (int): Number of shares.
        weighted_price (float): Weighted-average exercise price per share.

    Returns:
        float: Total dollar amount (not yet in millions).
    """

    return compute_plan_dollar_value(shares, weighted_price)


@_make_tool
def convert_to_millions_tool(amount_dollars: float, decimals: int = 1) -> float:
    """Convert a dollar amount to *millions* of USD.

    Args:
        amount_dollars (float): Absolute dollar figure.
        decimals (int): Number of decimal places to round to (default 1).

    Returns:
        float: Amount expressed in millions of dollars.
    """

    return convert_to_millions(amount_dollars, decimals)


@_make_tool
def get_most_recent_year_tool(plan_id: int) -> Optional[int]:
    """Return the most recent disclosure year recorded for ``plan_id``.

    Args:
        plan_id (int): Internal plan identifier.

    Returns:
        Optional[int]: Latest fiscal year or ``None`` if none exist.
    """

    return get_most_recent_year(plan_id)


# ---------------------------------------------------------------------------
# Export the list of tools expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_plan_categories_tool,
    get_plan_id_by_category_tool,
    list_available_years_tool,
    fetch_shares_tool,
    fetch_weighted_price_tool,
    compute_plan_dollar_value_tool,
    convert_to_millions_tool,
    get_most_recent_year_tool,
]
