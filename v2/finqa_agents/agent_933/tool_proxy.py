from __future__ import annotations

"""Tool-proxy module that re-exports all high-level helpers from tools_augmented
as smolagents-compatible tools.

It is intentionally thin – the actual business logic lives in
`tools_augmented.py`.  We only decorate those callables with
`smolagents.tools.tool` so that *smolagents* can discover and invoke them at
runtime.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# Business-domain helpers ---------------------------------------------------
from tools_augmented import (
    list_segments,
    list_facility_types,
    get_facility_breakdown,
    get_floor_space_for_segment_year,
    get_overall_floor_space,
    sum_floor_space,
)

# ---------------------------------------------------------------------------
# Thin wrappers – no additional logic, just the @_make_tool decoration
# ---------------------------------------------------------------------------

@_make_tool
def list_segments_tool() -> List[str]:
    """Return names of all business segments present in the database."""

    return list_segments()


@_make_tool
def list_facility_types_tool() -> List[str]:
    """Return the recognised facility-type categories (owned / leased / gov_owned)."""

    return list_facility_types()


@_make_tool
def get_facility_breakdown_tool(segment_name: str, fiscal_year: int) -> Dict[str, float]:  # type: ignore[override]
    """Return the floor-space split for *one* segment in *one* fiscal year.

    Args:
        segment_name: Business-segment name (case-insensitive).
        fiscal_year:  Four-digit fiscal year (e.g., 2013).

    Returns:
        Mapping from facility-type → square-feet-in-millions.
    """

    return get_facility_breakdown(segment_name, fiscal_year)


@_make_tool
def get_floor_space_for_segment_year_tool(segment_name: str, fiscal_year: int) -> float:  # noqa: E501
    """Return the *total* floor space (millions of sq-ft) for a segment in a year.

    Args:
        segment_name: Business-segment name (case-insensitive).
        fiscal_year:  Four-digit fiscal year (e.g., 2013).

    Returns:
        Total floor space in millions of square feet for the specified segment-year.
    """

    return get_floor_space_for_segment_year(segment_name, fiscal_year)


@_make_tool
def get_overall_floor_space_tool(fiscal_year: int) -> float:
    """Return the company-wide floor space (millions of sq-ft) for the given year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g., 2013).

    Returns:
        Aggregate floor space in millions of square feet across all segments.
    """

    return get_overall_floor_space(fiscal_year)


@_make_tool
def sum_floor_space_tool(values: List[float]) -> float:  # type: ignore[override]
    """Return the arithmetic sum of the provided *values*.

    Args:
        values: List of numeric values (e.g., [5.8, 2.7, 14.2]).

    Returns:
        The sum of the numbers as a float.
    """

    return sum_floor_space(values)


# ---------------------------------------------------------------------------
# Public tool registry expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_segments_tool,
    list_facility_types_tool,
    get_facility_breakdown_tool,
    get_floor_space_for_segment_year_tool,
    get_overall_floor_space_tool,
    sum_floor_space_tool,
]
