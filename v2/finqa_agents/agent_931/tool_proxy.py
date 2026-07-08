from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the finance-domain helpers defined in ``tools_augmented.py`` as
HuggingFace *smolagents* tools so that *agent_runner.py* can import and use
them.  Every wrapper is decorated with ``@_make_tool`` and carries explicit
return-type annotations, allowing *smolagents* to auto-generate the JSON
schemas required for structured tool calls.
"""

from typing import List, Tuple, Dict, Any

# ---------------------------------------------------------------------------
# Domain-specific primitive functions (DB wrappers)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_revenue_segments,
    list_categories_for_segment,
    list_years_with_data,
    get_category_revenue,
    compute_mean,
    top_categories_by_revenue,
    aggregate_segment_revenue,
)

# ---------------------------------------------------------------------------
# smolagents decorator – fall back to a no-op if the package is absent so that
# import-time does not fail in environments that merely type-check the file.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover

    def _make_tool(func=None, **kwargs):  # type: ignore
        """Graceful fallback that returns the function unchanged when
        *smolagents* is unavailable (e.g., during static analysis).
        """

        def decorator(f):  # noqa: D401 – simple passthrough
            return f

        return decorator if func is None else func


# ---------------------------------------------------------------------------
# Tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_revenue_segments_tool() -> List[str]:
    """Return a sorted list with the names of all business segments."""

    return list_revenue_segments()


@_make_tool
def list_categories_for_segment_tool(segment: str) -> List[str]:
    """Given *segment*, list all revenue categories that belong to it.

    Args:
        segment: Business segment name (e.g., "investing & lending").
    Returns:
        Alphabetically-sorted category names.
    """

    return list_categories_for_segment(segment)


@_make_tool
def list_years_with_data_tool(segment: str, category: str) -> List[int]:
    """Return the fiscal years for which (*segment*, *category*) has data.

    Args:
        segment: Segment name.
        category: Category inside the segment.
    Returns:
        Sorted list of integer years.
    """

    return list_years_with_data(segment, category)


@_make_tool
def get_category_revenue_tool(segment: str, category: str, year: int) -> float:
    """Fetch revenue (millions USD) for the given triple.

    Args:
        segment: Segment name.
        category: Category name.
        year: Fiscal year.
    Returns:
        Revenue expressed in millions of dollars.
    """

    return get_category_revenue(segment, category, year)


@_make_tool
def compute_mean_tool(values: List[float]) -> float:
    """Arithmetic mean of *values*.

    Args:
        values: List of numeric values.
    Returns:
        Mean of the list.
    """

    return compute_mean(values)


# ------------------------- supplementary / exploration tools ---------------


@_make_tool
def top_categories_by_revenue_tool(year: int, top_n: int = 3) -> List[Tuple[str, str, float]]:
    """Return the *top_n* highest-revenue categories for *year*.

    Args:
        year: Fiscal year of interest.
        top_n: Number of rows to return (default 3).
    Returns:
        List of tuples (segment, category, revenue_millions).
    """

    return top_categories_by_revenue(year, top_n)


@_make_tool
def aggregate_segment_revenue_tool(year: int) -> Dict[str, float]:
    """Aggregate total revenue by segment for *year*.

    Args:
        year: Fiscal year.
    Returns:
        Mapping: segment → total revenue (millions).
    """

    return aggregate_segment_revenue(year)


# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_revenue_segments_tool,
    list_categories_for_segment_tool,
    list_years_with_data_tool,
    get_category_revenue_tool,
    compute_mean_tool,
    top_categories_by_revenue_tool,
    aggregate_segment_revenue_tool,
]
