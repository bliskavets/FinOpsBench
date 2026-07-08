from __future__ import annotations

"""tool_proxy.py

This module exposes the helper functions defined in *tools_augmented.py* as
smol-agents compatible tools so that they can be consumed by *agent_runner.py*.

Every function below is a very thin wrapper around its namesake in
``tools_augmented``.  The only purpose of the wrapper is to decorate it with
``@_make_tool`` so that *smolagents* recognises it as an invocable tool at run
-time.
"""

from typing import List

from tools_augmented import (
    list_acquisitions,
    get_acquisition_segment,
    get_purchase_price,
    get_intangible_category_names,
    get_allocation_for_acquisition_category,
    sum_allocations_for_categories,
    get_total_tangible_allocations,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools – wrappers around the domain helper functions                    #
###############################################################################


@_make_tool
def list_acquisitions_tool() -> List[str]:
    """Return the names of all acquisitions stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list of acquisition names.
    """

    return list_acquisitions()


@_make_tool
def get_acquisition_segment_tool(acquisition_name: str) -> str:
    """Return the reporting segment that contains the specified acquisition.

    Args:
        acquisition_name: Exact acquisition name (e.g. "Star Pizza").
    Returns:
        Segment label (e.g. "Corrugated Packaging").
    """

    return get_acquisition_segment(acquisition_name)


@_make_tool
def get_purchase_price_tool(acquisition_name: str) -> float:
    """Return the total purchase price for *acquisition_name*.

    Args:
        acquisition_name: Name of the acquisition.
    Returns:
        Purchase price in millions of U.S. dollars.
    """

    return get_purchase_price(acquisition_name)


@_make_tool
def get_intangible_category_names_tool() -> List[str]:
    """Return the list of allocation-category names flagged as intangible.

    Returns:
        List[str]: Category names such as "goodwill".
    """

    return get_intangible_category_names()


@_make_tool
def get_allocation_for_acquisition_category_tool(acquisition_name: str, category_name: str) -> float:
    """Return the amount allocated to *category_name* for *acquisition_name*.

    Args:
        acquisition_name: Target acquisition.
        category_name: Allocation-category label (e.g. "goodwill").
    Returns:
        Allocation amount (millions of U.S. dollars).  Returns 0.0 if no such
        allocation exists.
    """

    return get_allocation_for_acquisition_category(acquisition_name, category_name)


@_make_tool
def sum_allocations_for_categories_tool(acquisition_name: str, category_names: List[str]) -> float:
    """Return the combined allocation for the provided *category_names*.

    Args:
        acquisition_name: Target acquisition.
        category_names: List of category names whose allocations will be summed.
    Returns:
        Total allocation (millions of U.S. dollars).
    """

    return sum_allocations_for_categories(acquisition_name, category_names)


@_make_tool
def get_total_tangible_allocations_tool(acquisition_name: str) -> float:
    """Return the aggregate allocation that is *not* intangible (i.e., tangible).

    Args:
        acquisition_name: Target acquisition.
    Returns:
        Total tangible allocation (millions of U.S. dollars).
    """

    return get_total_tangible_allocations(acquisition_name)

###############################################################################
# The list that *agent_runner.py* expects                                     #
###############################################################################

TOOLS = [
    list_acquisitions_tool,
    get_acquisition_segment_tool,
    get_purchase_price_tool,
    get_intangible_category_names_tool,
    get_allocation_for_acquisition_category_tool,
    sum_allocations_for_categories_tool,
    get_total_tangible_allocations_tool,
]
