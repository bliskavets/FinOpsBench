from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the *domain* helper-functions implemented in ``tools_augmented.py``
through the HuggingFace *smolagents* ``@tool`` wrapper so that they can be
invoked by an LLM agent at run-time.

The public surface that the agent will see (function names + docstrings)
mirrors the description already given in ``agent_system_prompt.txt``.  We
also expose a couple of *decoy* helpers to match the richer tools list used
in the original environment.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import *primitive* helpers that touch the SQLite finance database
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_id,
    get_available_regions_for_segment_year,
    get_segment_region_net_sales,
    get_company_total_net_sales,
    calculate_percentage,
    # --- decoys -----------------------------------------------------------
    get_segment_category,
    get_total_sales_for_region,
)

###############################################################################
# Wrappers – each primitive helper becomes a first-class *Tool* object
###############################################################################


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Return the *internal* integer ID assigned to the specified reporting
    segment.

    Args:
        segment_name: Human-readable segment label (case-insensitive).
    Returns:
        Numeric primary-key ID used inside the database.
    """
    return get_segment_id(segment_name)


@_make_tool
def get_available_regions_for_segment_year_tool(segment_name: str, fiscal_year: int) -> List[str]:
    """List every geographic region for which *regional* net-sales data exists
    for the given ``segment_name`` and ``fiscal_year``.

    Args:
        segment_name: Reporting segment name (e.g. "Food and Ingredients").
        fiscal_year: Four-digit fiscal year (e.g. 2005).
    Returns:
        Sorted list of region strings, e.g. ["APAC", "EMEA", "Americas"].
    """
    return get_available_regions_for_segment_year(segment_name, fiscal_year)


@_make_tool
def get_segment_region_net_sales_tool(segment_name: str, fiscal_year: int, region: str) -> int:
    """Fetch net-sales (in **millions of USD**) for a single *segment/year/region* tuple.

    Args:
        segment_name: Segment whose sales are requested.
        fiscal_year: Fiscal year (e.g. 2005).
        region: Geographic region (e.g. "EMEA").
    Returns:
        Net-sales expressed in millions of USD as an integer.
    """
    return get_segment_region_net_sales(segment_name, fiscal_year, region)


@_make_tool
def get_company_total_net_sales_tool(fiscal_year: int) -> int:
    """Return company-wide *total* net-sales (millions USD) for the specified fiscal year.

    Args:
        fiscal_year: Fiscal year, e.g. 2005.
    Returns:
        Total net-sales in millions of USD.
    """
    return get_company_total_net_sales(fiscal_year)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 0) -> str:
    """Calculate ``part / whole × 100`` and return it as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        decimals: Number of decimal places to include (default 0).
    Returns:
        Percentage suffixed with "%", e.g. "26%" or "26.3%".
    """
    return calculate_percentage(part, whole, decimals)

###############################################################################
# Supplementary / distraction tools – not required for the optimal reasoning
###############################################################################


@_make_tool
def get_segment_category_tool(segment_name: str) -> str:
    """Return the business-category label (core / support / etc.) for a segment.

    Args:
        segment_name: Name of the reporting segment.
    Returns:
        Category string.
    """
    return get_segment_category(segment_name)


@_make_tool
def get_total_sales_for_region_tool(region: str, fiscal_year: int) -> int:
    """Aggregate *all segments'* sales for one region in a given fiscal year.

    Purely informational – **not** needed to answer the main question but
    exposed to mirror the original augmented environment.

    Args:
        region: Geographic region (e.g. "APAC").
        fiscal_year: Fiscal year (e.g. 2005).
    Returns:
        Aggregate net-sales in millions USD.
    """
    return get_total_sales_for_region(region, fiscal_year)


# ---------------------------------------------------------------------------
# Registry – list of tool objects that agent_runner.py will import
# ---------------------------------------------------------------------------

TOOLS = [
    get_segment_id_tool,
    get_available_regions_for_segment_year_tool,
    get_segment_region_net_sales_tool,
    get_company_total_net_sales_tool,
    calculate_percentage_tool,
    # decoys
    get_segment_category_tool,
    get_total_sales_for_region_tool,
]
