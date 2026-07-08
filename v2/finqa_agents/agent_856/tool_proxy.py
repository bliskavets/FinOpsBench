from __future__ import annotations

"""tool_proxy.py – smolagents-compatible wrappers around *tools_augmented*
===========================================================================
The *agent_runner.py* script loads a list called ``TOOLS`` from this module.
Each element of that list must be a **smolagents Tool object** produced by
wrapping a plain Python function with the ``@smolagents.tools.tool``
decorator.

All business logic already exists in *tools_augmented.py* – this file merely
adds the required docstrings (with explicit *Args* / *Returns* sections so
that *smolagents* can auto-generate the JSON schema) and exposes the wrapped
callables.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Re-export of the low-level helpers from *tools_augmented*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years as _list_available_years,
    get_net_revenue as _get_net_revenue,
    compute_net_revenue_change as _compute_net_revenue_change,
    list_variance_categories as _list_variance_categories,
    list_items_in_category as _list_items_in_category,
    get_item_id as _get_item_id,
    get_variance_amount as _get_variance_amount,
    list_items_with_variance_window as _list_items_with_variance_window,
    get_operating_income as _get_operating_income,
    compute_operating_income_change as _compute_operating_income_change,
)

###############################################################################
# Public tool wrappers                                                        #
###############################################################################

@_make_tool
def list_available_years() -> List[int]:
    """Return all fiscal years that have *net-revenue* data stored.

    Args:
    Returns:
        A list of fiscal years in ascending order (e.g. ``[2013, 2014, 2015]``).
    """
    return _list_available_years()


@_make_tool
def get_net_revenue(year: int) -> float:
    """Return the company’s net revenue for a specific fiscal *year*.

    Args:
        year: Fiscal year for which the net revenue is requested (e.g. ``2016``).
    Returns:
        Net revenue expressed in **millions of USD** for the supplied *year*.
    """
    return _get_net_revenue(year)


@_make_tool
def compute_net_revenue_change(from_year: int, to_year: int) -> float:
    """Compute the change in net revenue between two fiscal years.

    Args:
        from_year: Starting fiscal year of the comparison window (e.g. ``2015``).
        to_year:   Ending fiscal year   of the comparison window (e.g. ``2016``).
    Returns:
        Net-revenue delta in millions of USD calculated as
        ``net_revenue(to_year) − net_revenue(from_year)``.
    """
    return _compute_net_revenue_change(from_year, to_year)


@_make_tool
def list_variance_categories() -> List[str]:
    """Return all variance *category* names present in the database.

    Args:
    Returns:
        Category names in alphabetical order (noise + useful ones).
    """
    return _list_variance_categories()


@_make_tool
def list_items_in_category(category_name: str) -> List[str]:
    """List all variance items that belong to a given *category*.

    Args:
        category_name: The category name exactly as stored in the DB
                        (case-sensitive, e.g. ``"Price Effects"``).
    Returns:
        A list of variance item names that fall under *category_name* in
        alphabetical order.
    """
    return _list_items_in_category(category_name)


@_make_tool
def get_item_id(item_name: str) -> int:
    """Retrieve the internal ``item_id`` for a variance *item_name*.

    Args:
        item_name: Human-readable variance item name (case-insensitive,
                   leading/trailing spaces ignored).
    Returns:
        The integer ``item_id`` corresponding to *item_name*.
    """
    return _get_item_id(item_name)


@_make_tool
def get_variance_amount(item_id: int, from_year: int, to_year: int) -> float:
    """Return the variance amount associated with *item_id* for a year window.

    Args:
        item_id:   Internal identifier obtained via :pyfunc:`get_item_id`.
        from_year: Starting fiscal year of the window.
        to_year:   Ending   fiscal year of the window.
    Returns:
        Variance amount in **millions of USD** (can be negative).
    """
    return _get_variance_amount(item_id, from_year, to_year)


@_make_tool
def list_items_with_variance_window(from_year: int, to_year: int) -> List[str]:
    """Return names of variance items that have data for a year-on-year window.

    Args:
        from_year: Starting fiscal year.
        to_year:   Ending fiscal year.
    Returns:
        A list of variance item names that contain a recorded variance amount
        for the specified *from_year → to_year* window.
    """
    return _list_items_with_variance_window(from_year, to_year)

# ---------------------------------------------------------------------------
# Distraction / noise tools – exposed to mirror the environment in *agent.py*
# ---------------------------------------------------------------------------

@_make_tool
def get_operating_income(year: int) -> float:
    """Return the company’s operating income for *year* (irrelevant to task).

    Args:
        year: Fiscal year of interest.
    Returns:
        Operating income in millions of USD for the provided *year*.
    """
    return _get_operating_income(year)


@_make_tool
def compute_operating_income_change(from_year: int, to_year: int) -> float:
    """Compute the change in operating income between two fiscal years.

    Args:
        from_year: Starting fiscal year.
        to_year:   Ending fiscal year.
    Returns:
        Operating-income delta in millions of USD computed as
        ``operating_income(to_year) − operating_income(from_year)``.
    """
    return _compute_operating_income_change(from_year, to_year)

# ---------------------------------------------------------------------------
# The list that *agent_runner.py* imports
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years,
    get_net_revenue,
    compute_net_revenue_change,
    list_variance_categories,
    list_items_in_category,
    get_item_id,
    get_variance_amount,
    list_items_with_variance_window,
    # noise tools
    get_operating_income,
    compute_operating_income_change,
]
