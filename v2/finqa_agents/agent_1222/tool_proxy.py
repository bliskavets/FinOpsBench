from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Wrap the helper functions defined in ``tools_augmented.py`` with the
``@smolagents.tools.tool`` decorator so that they can be invoked by a
*smolagents* ``ToolCallingAgent``.  The decorated callables are exposed via
``TOOLS`` – the list that `agent_runner.py` imports.
"""

from typing import Any, Dict, List, Optional

from tools_augmented import (
    list_acquisitions_by_year,
    get_purchase_month,
    get_total_price_million,
    get_allocation_amount_million,
    list_distinct_categories,
    average_allocation_amount,
    list_acquisitions_by_city,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (needed for the optimal reasoning chain)
###############################################################################


@_make_tool
def list_acquisitions_by_year_tool(year: int) -> List[Dict[str, Any]]:
    """Return metadata for all acquisitions that occurred in *year*.

    Args:
        year: Calendar year, e.g. ``2007``.

    Returns:
        A list where every element is a dictionary with keys ``id``,
        ``purchase_date`` (ISO string) and ``description``.
    """
    return list_acquisitions_by_year(year)


@_make_tool
def get_purchase_month_tool(acquisition_id: int) -> int:
    """Return the numeric month (1–12) in which the acquisition closed.

    Args:
        acquisition_id: Primary-key identifier of the acquisition row.

    Returns:
        Integer month (1 = January … 12 = December).
    """
    return get_purchase_month(acquisition_id)


@_make_tool
def get_total_price_million_tool(acquisition_id: int) -> float:
    """Return the total purchase price (in millions of USD) for the acquisition.

    Args:
        acquisition_id: Primary-key of the acquisition.

    Returns:
        Total purchase price expressed in **millions** of USD.
    """
    return get_total_price_million(acquisition_id)


@_make_tool
def get_allocation_amount_million_tool(
    acquisition_id: int, 
    category_name: str
) -> Optional[float]:
    """Return the amount allocated to *category_name* within an acquisition.

    Args:
        acquisition_id: Primary-key of the acquisition.
        category_name: Exact allocation-category name (e.g. "In-Service Real Estate Assets").

    Returns:
        Allocation amount in millions of USD, or ``None`` if that category is
        not recorded for the acquisition.
    """
    return get_allocation_amount_million(acquisition_id, category_name)


###############################################################################
# Additional / distraction tools (not strictly necessary to solve the task)
###############################################################################


@_make_tool
def list_distinct_categories_tool() -> List[str]:
    """Return all distinct allocation-category names present in the database.

    Args:
        None

    Returns:
        Alphabetically-sorted list of category names.
    """
    return list_distinct_categories()


@_make_tool
def average_allocation_amount_tool(year: int, category_name: str) -> Optional[float]:
    """Return the *average* allocation (millions) to a category across one *year*.

    This helper is provided mainly as a red-herring; it is **not** required for
    the optimal reasoning path, but an LLM agent might call it while
    exploring.

    Args:
        year: Calendar year for which the average should be computed (e.g. ``2007``).
        category_name: The allocation category whose average amount is desired.

    Returns:
        Average allocation amount (millions of USD) or ``None`` if no matching
        rows exist.
    """
    return average_allocation_amount(year, category_name)


@_make_tool
def list_acquisitions_by_city_tool(city: str) -> List[int]:
    """Return acquisition IDs for transactions that closed in the given *city*.

    Args:
        city: Case-sensitive city name, for example ``"Houston"``.

    Returns:
        Sorted list of acquisition IDs.
    """
    return list_acquisitions_by_city(city)


###############################################################################
# The list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_acquisitions_by_year_tool,
    get_purchase_month_tool,
    get_total_price_million_tool,
    get_allocation_amount_million_tool,
    list_distinct_categories_tool,
    average_allocation_amount_tool,
    list_acquisitions_by_city_tool,
]
