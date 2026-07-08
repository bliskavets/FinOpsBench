from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
This module exposes the exact same executable surface (six callable tools)
that live in *tools_augmented.py*, but re-exported through the
`@smolagents.tools.tool` decorator so that a *smolagents* `ToolCallingAgent`
can discover and invoke them.  The agent-runner script simply imports the
`TOOLS` list defined below and feeds it to the agent constructor.
"""

from typing import List, Tuple, Dict  # noqa: F401 – used in type annotations

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_revenue_categories_by_segment,
    fetch_variance_amount_by_category_id,
    round_to_nearest_five,
    # supplementary / distraction helpers
    list_all_segments,
    get_top_variance_categories,
    fetch_total_variance_for_segment,
)

###############################################################################
# Core tools – required for the optimal reasoning chain                       #
###############################################################################


@_make_tool
def list_revenue_categories_by_segment_tool(segment: str) -> List[Tuple[int, str]]:
    """Return revenue-variance categories that belong to *segment*.

    Args:
        segment: Business segment name (e.g., "Retail").
    Returns:
        A list of `(category_id, name)` tuples sorted alphabetically.
    """
    return list_revenue_categories_by_segment(segment)


@_make_tool
def fetch_variance_amount_by_category_id_tool(category_id: int, fiscal_year: int) -> float:
    """Fetch a variance amount (in millions USD) for a category / year.

    Args:
        category_id: Identifier of the revenue-variance category.
        fiscal_year: Fiscal year (e.g., 2007).
    Returns:
        Variance amount in millions of dollars (may be negative).
    """
    return fetch_variance_amount_by_category_id(category_id, fiscal_year)


@_make_tool
def round_to_nearest_five_tool(percent_value: float) -> int:
    """Round *percent_value* to the nearest multiple of five.

    Args:
        percent_value: Raw percentage value (e.g., 36.3).
    Returns:
        Integer percentage rounded to the nearest 5 (e.g., 35).
    """
    return round_to_nearest_five(percent_value)

###############################################################################
# Supplementary / distraction tools – not necessary for the minimal solution  #
###############################################################################


@_make_tool
def list_all_segments_tool() -> List[str]:
    """List all distinct business segments present in the database.

    Args:
    Returns:
        A list of segment names (strings).
    """
    return list_all_segments()


@_make_tool
def get_top_variance_categories_tool(fiscal_year: int, n: int = 5) -> List[Tuple[str, float]]:
    """Return the *n* categories with largest absolute variances for *year*.

    Args:
        fiscal_year: Year of interest (e.g., 2007).
        n: Number of categories to return (default 5).
    Returns:
        A list of `(category_name, amount_millions)` tuples ordered by magnitude.
    """
    return get_top_variance_categories(fiscal_year, n)


@_make_tool
def fetch_total_variance_for_segment_tool(segment: str, fiscal_year: int) -> float:
    """Sum variances for all categories in *segment* for a given year.

    Args:
        segment: Business segment name.
        fiscal_year: Fiscal year (e.g., 2007).
    Returns:
        Total variance (in millions USD) for that segment and year.
    """
    return fetch_total_variance_for_segment(segment, fiscal_year)

###############################################################################
# The list imported by agent_runner.py                                        #
###############################################################################

TOOLS = [
    list_revenue_categories_by_segment_tool,
    fetch_variance_amount_by_category_id_tool,
    round_to_nearest_five_tool,
    # decoy tools
    list_all_segments_tool,
    get_top_variance_categories_tool,
    fetch_total_variance_for_segment_tool,
]
