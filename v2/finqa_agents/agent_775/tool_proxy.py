from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the primitive helper functions living in ``tools_augmented.py`` as
*smolagents* **Tool** objects so they can be invoked by the LLM via
``agent_runner.py``.

The only responsibilities of this file are to:
1. import the low-level Python functions that actually query the SQLite DB;
2. wrap every such function with the ``@smolagents.tools.tool`` decorator so
   that *smolagents* can auto-generate JSON-schemas for calls; and
3. collect the decorated callables in the ``TOOLS`` list which
   ``agent_runner.py`` expects to import.
"""

from typing import List, Optional, Tuple

from smolagents.tools import tool as _make_tool  # type: ignore – provided at runtime

from tools_augmented import (
    list_available_segments,
    get_categories_for_segment_year,
    get_annual_revenue,
    get_annual_total_revenue,
    get_quarterly_revenue,
    get_top_segments_by_total_revenue,
)

###############################################################################
# 1️⃣  Wrap low-level helper functions as *smolagents* Tool objects
###############################################################################

@_make_tool
def list_available_segments_tool() -> List[str]:
    """Return all business segments contained in the structured dataset.

    Args:
        None
    Returns:
        List[str]: Sorted list of segment names, e.g.
        ``["Investing & Lending", "Institutional Client Services", …]``.
    """
    return list_available_segments()


@_make_tool
def get_categories_for_segment_year_tool(segment_name: str, year: int) -> List[str]:
    """Return the revenue categories reported for *segment_name* in *year*.

    Args:
        segment_name: Exact business-segment name (case-sensitive) stored in the
            database, e.g. ``"Investing & Lending"``.
        year: Four-digit fiscal year, e.g. ``2013``.
    Returns:
        List[str]: Alphabetically-sorted category names such as
        ``["equity securities", "other"]``.
    """
    return get_categories_for_segment_year(segment_name, year)


@_make_tool
def get_annual_revenue_tool(segment_name: str, year: int, category_name: str) -> Optional[float]:
    """Return annual revenue (USD *millions*) for a specific category.

    Args:
        segment_name: Business segment whose revenue is requested.
        year: Fiscal year of interest.
        category_name: Revenue category to look up, e.g. ``"equity securities"``.
    Returns:
        Optional[float]: Revenue in millions; ``None`` if no record exists.
    """
    return get_annual_revenue(segment_name, year, category_name)


@_make_tool
def get_annual_total_revenue_tool(segment_name: str, year: int) -> Optional[float]:
    """Return *total* net revenues (USD *millions*) for *segment_name* in *year*.

    Args:
        segment_name: Business segment whose total revenue is requested.
        year: Fiscal year of interest.
    Returns:
        Optional[float]: Total revenue in millions; ``None`` if unavailable.
    """
    return get_annual_total_revenue(segment_name, year)


# ---------------------------- Noise / distraction tools ---------------------

@_make_tool
def get_quarterly_revenue_tool(segment_name: str, year: int, quarter: str, category_name: str) -> Optional[float]:
    """Return *quarterly* revenue (USD *millions*) for additional granularity.

    Args:
        segment_name: Business segment.
        year: Fiscal year, e.g. ``2013``.
        quarter: One of ``"Q1"``, ``"Q2"``, ``"Q3"`` or ``"Q4"``.
        category_name: Revenue category.
    Returns:
        Optional[float]: Quarterly revenue in millions, or ``None`` if missing.
    """
    return get_quarterly_revenue(segment_name, year, quarter, category_name)


@_make_tool
def get_top_segments_by_total_revenue_tool(year: int, limit: int = 3) -> List[Tuple[str, float]]:
    """Return the *limit* segments with the highest total revenue in *year*.

    Args:
        year: Fiscal year to evaluate.
        limit: Maximum number of segments to return (default **3**).
    Returns:
        List[Tuple[str, float]]: Each tuple contains
        ``(segment_name, total_revenue_millions)``.
    """
    return get_top_segments_by_total_revenue(year, limit)


###############################################################################
# 2️⃣  Aggregate the decorated tools into the list expected by agent_runner.py
###############################################################################

TOOLS = [
    list_available_segments_tool,
    get_categories_for_segment_year_tool,
    get_annual_revenue_tool,
    get_annual_total_revenue_tool,
    get_quarterly_revenue_tool,            # noise / optional
    get_top_segments_by_total_revenue_tool # noise / optional
]

__all__ = ["TOOLS"]