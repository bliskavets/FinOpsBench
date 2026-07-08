from __future__ import annotations

"""tool_proxy.py

A thin wrapper that exposes the helpers defined in *tools_augmented.py* as
`smolagents` compatible Tool objects.  The list of exported tools is provided
via the public variable `TOOLS`, which `agent_runner.py` imports.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_categories,
    list_years_for_category,
    list_items_for_category_year,
    get_amount_for_item,
    get_total_amount_for_category_year,
    get_random_marketing_spend,
)

###############################################################################
# Wrapper functions – one per helper – each decorated with @_make_tool
###############################################################################

@_make_tool
def list_categories_tool() -> List[str]:
    """Return every high-level spending / expense category present in the DB.

    Returns:
        list[str]: Alphabetically sorted category names.
    """
    return list_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """List all fiscal years that contain data for the given *category*.

    Args:
        category_name: Category whose years should be enumerated (case-insensitive).
    Returns:
        list[int]: Sorted list of fiscal years.
    """
    return list_years_for_category(category_name)


@_make_tool
def list_items_for_category_year_tool(category_name: str, year: int) -> List[str]:
    """Return all item labels recorded within the specified (category, year).

    Args:
        category_name: Category name (case-insensitive).
        year: Fiscal year of interest (e.g., 2013).
    Returns:
        list[str]: Alphabetically sorted item names.
    """
    return list_items_for_category_year(category_name, year)


@_make_tool
def get_amount_for_item_tool(
    category_name: str, year: int, item_name: str
) -> Optional[float]:
    """Fetch the amount (in millions of USD) for an exact (category, year, item).

    Args:
        category_name: Category name (case-insensitive).
        year: Fiscal year.
        item_name: Exact item label (case-insensitive).
    Returns:
        float | None: Dollar amount in millions, or *None* if not found.
    """
    return get_amount_for_item(category_name, year, item_name)


# ---------------------------- Distractor helpers ----------------------------

@_make_tool
def get_total_amount_for_category_year_tool(
    category_name: str, year: int
) -> Optional[float]:
    """Return the *sum* of all items inside the (category, year) slice.

    Args:
        category_name: Category to aggregate.
        year: Fiscal year.
    Returns:
        float | None: Aggregate amount in millions of USD, or *None*.
    """
    return get_total_amount_for_category_year(category_name, year)


@_make_tool
def get_random_marketing_spend_tool(year: int) -> Optional[float]:
    """Return a random marketing-spend line for the given year (pure noise).

    Args:
        year: Fiscal year from which to sample a marketing item.
    Returns:
        float | None: Amount in millions, or *None* if no marketing data exists.
    """
    return get_random_marketing_spend(year)


###############################################################################
# Public export – this is what agent_runner.py expects to import.
###############################################################################

TOOLS = [
    list_categories_tool,
    list_years_for_category_tool,
    list_items_for_category_year_tool,
    get_amount_for_item_tool,
    get_total_amount_for_category_year_tool,
    get_random_marketing_spend_tool,
]