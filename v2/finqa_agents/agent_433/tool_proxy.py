from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
This module exposes the exact same callable tools that exist in
`tools_augmented.py`, but wraps each one with the `@tool` decorator from
*smolagents* so that they can be consumed by a `ToolCallingAgent`.

The agent_runner.py script simply imports the list `TOOLS` from this file
and passes it to the agent constructor – nothing else is required.
---------------------------------------------------------------------
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
#  Domain-level business logic implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_award_categories,
    get_years_for_award_category,
    get_vested_units,
    compute_average,
    get_payout_units,
    compute_median,
)

# ---------------------------------------------------------------------------
#  Decorated wrappers – the LLM can only invoke *these* callables directly.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_award_categories_tool() -> List[str]:
    """Return every award-category name present in the dataset."""

    return list_available_award_categories()


@_make_tool
def get_years_for_award_category_tool(category_name: str) -> List[int]:
    """List fiscal years that have vested-unit data for a given award category.

    Args:
        category_name: The award-category name to inspect (e.g., "performance").
    Returns:
        A sorted list of fiscal years (integers) that contain vested-unit
        records for the specified category.
    """

    return get_years_for_award_category(category_name)


@_make_tool
def get_vested_units_tool(category_name: str, year: int) -> int:
    """Fetch the vested performance share-unit amount for *category* & *year*.

    Args:
        category_name: Award-category name (e.g., "performance").
        year: Fiscal year of interest (e.g., 2012).
    Returns:
        The number of vested performance share units for that combination.
    """

    return get_vested_units(category_name, year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values* rounded to one decimal place.

    Args:
        values: List of numeric values.
    Returns:
        The average of the supplied values, rounded to one decimal place.
    """

    return compute_average(values)


# --------------------------  Decoy / supplementary  --------------------------

@_make_tool
def get_payout_units_tool(category_name: str, year: int) -> Optional[int]:
    """Return payout-unit information for a category/year when it exists.

    Args:
        category_name: Award-category name (e.g., "performance").
        year: Fiscal year (e.g., 2013).
    Returns:
        The number of payout units if present; otherwise *None*.
    """

    return get_payout_units(category_name, year)


@_make_tool
def compute_median_tool(values: List[float]) -> float:
    """Compute the median of *values* rounded to two decimal places.

    Args:
        values: List of numeric values.
    Returns:
        Median of the input list rounded to two decimal places.
    """

    return compute_median(values)


# ---------------------------------------------------------------------------
#  Export – the agent_runner.py expects a symbol named `TOOLS` containing a
#  list of the callable tool objects.
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_award_categories_tool,
    get_years_for_award_category_tool,
    get_vested_units_tool,
    compute_average_tool,
    # ---- decoys -----------------------------------------------------------
    get_payout_units_tool,
    compute_median_tool,
]
