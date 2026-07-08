from __future__ import annotations

"""Proxy module that exposes the *exact* tools the agent-runner expects.

The functions below are thin wrappers around the domain helpers defined in
``tools_augmented.py``.  Each wrapper is decorated with
``@smolagents.tools.tool`` so that *smolagents* can discover the function
signatures and build the JSON schema automatically.

The list variable ``TOOLS`` is what ``agent_runner.py`` imports and passes to
``ToolCallingAgent``.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_snapshot_dates as _list_available_snapshot_dates,
    list_regions as _list_regions,
    describe_region as _describe_region,
    list_commitment_categories as _list_commitment_categories,
    list_categories_for_snapshot as _list_categories_for_snapshot,
    get_commitment_amount_millions as _get_commitment_amount_millions,
    get_region_total_for_snapshot as _get_region_total_for_snapshot,
    category_exists as _category_exists,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the decorator so that it becomes a *Tool* object
# ---------------------------------------------------------------------------


@_make_tool
def list_available_snapshot_dates_tool() -> List[str]:
    """Return every accounting snapshot date available in the database.

    Returns:
        A list of snapshot dates in ``YYYY-MM-DD`` format, ascending order.
    """

    return _list_available_snapshot_dates()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return all recognised geographic *region codes*.

    Returns:
        List of region codes such as ``["US", "OutsideUS", ...]``.
    """

    return _list_regions()


@_make_tool
def describe_region_tool(region_code: str) -> str:
    """Return human-readable name for a region code.

    Args:
        region_code: Short code (e.g. ``"US"``).

    Returns:
        Descriptive region name (e.g. ``"United States"``).
    """

    return _describe_region(region_code)


@_make_tool
def list_commitment_categories_tool() -> List[str]:
    """Return *all* commitment category names registered in the system.

    Returns:
        Sorted list of commitment-category names.
    """

    return _list_commitment_categories()


@_make_tool
def list_categories_for_snapshot_tool(date: str) -> List[str]:
    """Return commitment categories that have data for the given *date*.

    Args:
        date: Accounting snapshot date (``YYYY-MM-DD``).

    Returns:
        List of category names with any recorded amount on that date.
    """

    return _list_categories_for_snapshot(date)


@_make_tool
def get_commitment_amount_millions_tool(date: str, category: str, region_code: str) -> int:
    """Return the amount (USD millions) for (date, category, region).

    Args:
        date: Snapshot date (``YYYY-MM-DD``).
        category: Commitment-category name.
        region_code: Region code such as ``"US"``.

    Returns:
        Amount expressed in *millions of USD*.
    """

    return _get_commitment_amount_millions(date, category, region_code)


@_make_tool
def get_region_total_for_snapshot_tool(date: str, region_code: str) -> int:
    """Return the aggregate amount across *all* categories for a region/date.

    Args:
        date: Snapshot date (``YYYY-MM-DD``).
        region_code: Region code to aggregate.

    Returns:
        Total amount (USD millions) for the given region and date.
    """

    return _get_region_total_for_snapshot(date, region_code)


@_make_tool
def category_exists_tool(category_name: str) -> bool:
    """Check whether a commitment category exists in the system.

    Args:
        category_name: Exact commitment-category name.

    Returns:
        ``True`` if the category is present, else ``False``.
    """

    return _category_exists(category_name)


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_snapshot_dates_tool,
    list_regions_tool,
    describe_region_tool,
    list_commitment_categories_tool,
    list_categories_for_snapshot_tool,
    get_commitment_amount_millions_tool,
    get_region_total_for_snapshot_tool,
    category_exists_tool,
]
