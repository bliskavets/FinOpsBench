from __future__ import annotations

"""tool_proxy.py

Expose the exact set of *smolagents* Tool objects that the evaluation
harness (``agent_runner.py``) expects.

Each public function is a slim wrapper around a helper that lives in
``tools_augmented.py``.  The wrappers exist solely so we can decorate them
with ``@_make_tool`` which turns each one into a first-class
``smolagents.Tool`` instance capable of structured arguments.

A single list called ``TOOLS`` collects all wrappers and is what
``agent_runner.py`` ultimately imports.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_subcategories,
    get_year_end_aum,
    aggregate_aum,
    calculate_percentage,
    list_root_categories,
    get_daily_net_flow,
    get_random_equity_aum,
)

###############################################################################
# Core tools – actually required to solve the task
###############################################################################


@_make_tool
def list_subcategories_tool(parent_category: str) -> List[str]:
    """Return the *direct* sub-categories of a parent category.

    Args:
        parent_category: Name of the parent category (case-insensitive).

    Returns:
        A list containing the names of all immediate children.
    """

    return list_subcategories(parent_category)


@_make_tool
def get_year_end_aum_tool(category: str, year: int = 2015) -> Optional[float]:
    """Fetch the year-end AUM for a category.

    Args:
        category: Category whose AUM is requested.
        year: Calendar year of interest (defaults to 2015).

    Returns:
        The AUM figure (in millions of USD) if available, otherwise ``None``.
    """

    return get_year_end_aum(category, year)


@_make_tool
def aggregate_aum_tool(categories: List[str], year: int = 2015) -> float:
    """Sum the AUM for several categories.

    Args:
        categories: List of category names to aggregate.
        year: Calendar year whose values are summed (default 2015).

    Returns:
        The total AUM (in millions of USD) for all supplied categories.
    """

    return aggregate_aum(categories, year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Format ``part / whole`` as a percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        precision: Number of digits after the decimal point (default 2).

    Returns:
        A string such as "12.34%" representing the ratio.
    """

    return calculate_percentage(part, whole, precision)

###############################################################################
# Auxiliary / distraction tools – not needed for the optimal solution
###############################################################################


@_make_tool
def list_root_categories_tool() -> List[str]:
    """Return all top-level (root) categories.

    Args:
        None

    Returns:
        A list of root-level category names present in the database.
    """

    return list_root_categories()


@_make_tool
def get_daily_net_flow_tool(category: str, date_iso: str) -> Optional[float]:
    """Return the daily net flow for a category on a given date.

    Args:
        category: Category whose daily flow is requested.
        date_iso: Date in ISO format (YYYY-MM-DD).

    Returns:
        The net flow in millions of USD for that day, or ``None`` if missing.
    """

    return get_daily_net_flow(category, date_iso)


@_make_tool
def get_random_equity_aum_tool(year: int = 2015) -> Optional[float]:
    """Return the *equity* AUM for a given year (mostly a distraction).

    Args:
        year: Calendar year (default 2015).

    Returns:
        Equity AUM in millions of USD if the figure exists, else ``None``.
    """

    return get_random_equity_aum(year)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_subcategories_tool,
    get_year_end_aum_tool,
    aggregate_aum_tool,
    calculate_percentage_tool,
    list_root_categories_tool,
    get_daily_net_flow_tool,
    get_random_equity_aum_tool,
]
