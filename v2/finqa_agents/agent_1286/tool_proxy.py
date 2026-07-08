from __future__ import annotations

"""tool_proxy.py

Expose the business-logic helpers contained in *tools_augmented.py* to
HuggingFace's *smolagents* runtime.  Each helper is wrapped with
`@smolagents.tools.tool` so that the agent can discover its JSON schema and
call it at run-time.

The set of wrappers mirrors the public helpers exported by
`tools_augmented.py` – **nothing more, nothing less** – so an agent can solve
our financial-analysis task while also having a few distraction utilities at
hand.
"""

from typing import List, Tuple, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level helpers – imported from the synthetic tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segment_names as _list_all_segment_names,
    search_segment_by_keyword as _search_segment_by_keyword,
    get_segment_id as _get_segment_id,
    get_segment_sales as _get_segment_sales,
    list_business_units_in_segment as _list_business_units_in_segment,
    get_business_unit_id as _get_business_unit_id,
    get_business_unit_sales as _get_business_unit_sales,
    calculate_percentage as _calculate_percentage,
    segment_average_sales_over_years as _segment_average_sales_over_years,
    list_years_with_segment_sales_above as _list_years_with_segment_sales_above,
)

###############################################################################
# Wrapper functions (decorated)                                               #
###############################################################################


@_make_tool
def list_all_segment_names() -> List[str]:
    """Return a list of *all* corporate segment names present in the DB.

    Args:
    Returns:
        List of segment names in alphabetical order.
    """

    return _list_all_segment_names()


@_make_tool
def search_segment_by_keyword(keyword: str) -> List[Tuple[int, str]]:
    """Return a list of segments whose name contains a given keyword.

    Args:
        keyword: Sub-string to look for (case-insensitive).
    Returns:
        A list of tuples ``(id, name)`` for matching segments.
    """

    return _search_segment_by_keyword(keyword)


@_make_tool
def get_segment_id(segment_name: str) -> int:
    """Return the numeric id of the segment with the provided *exact* name.

    Args:
        segment_name: Segment name – comparison is case-insensitive.
    Returns:
        Primary-key id of the segment.
    """

    return _get_segment_id(segment_name)


@_make_tool
def get_segment_sales(segment_id: int, year: int) -> float:
    """Return the sales of the segment for the given fiscal year.

    Args:
        segment_id: Primary-key id of the segment.
        year: Fiscal year (e.g., 2004).
    Returns:
        Sales expressed in *millions* of USD.
    """

    return _get_segment_sales(segment_id, year)


@_make_tool
def list_business_units_in_segment(segment_id: int) -> List[Tuple[int, str]]:
    """List all business units belonging to a segment.

    Args:
        segment_id: Primary-key id of the segment.
    Returns:
        A list of tuples ``(business_unit_id, name)`` sorted by name.
    """

    return _list_business_units_in_segment(segment_id)


@_make_tool
def get_business_unit_id(segment_id: int, unit_name: str) -> int:
    """Return the id of the business unit named *unit_name* within a segment.

    Args:
        segment_id: Owning segment id.
        unit_name: Business-unit name (case-insensitive).
    Returns:
        Primary-key id of the business unit.
    """

    return _get_business_unit_id(segment_id, unit_name)


@_make_tool
def get_business_unit_sales(business_unit_id: int, year: int) -> float:
    """Return sales (in millions USD) for a business unit in the given year.

    Args:
        business_unit_id: Primary-key id of the business unit.
        year: Fiscal year.
    Returns:
        Sales expressed in *millions* of USD.
    """

    return _get_business_unit_sales(business_unit_id, year)


@_make_tool
def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """Return the rounded percentage that *numerator* represents of *denominator*.

    Args:
        numerator: Part value.
        denominator: Whole value – must be non-zero.
    Returns:
        Percentage string rounded to the nearest integer, e.g., "60%".
    """

    return _calculate_percentage(numerator, denominator)


# ---------------------------------------------------------------------------
# Additional (noise) helpers – not required for the optimal plan             
# ---------------------------------------------------------------------------

@_make_tool
def segment_average_sales_over_years(segment_id: int) -> float:
    """Return the historical average of a segment's sales (distractor helper).

    Args:
        segment_id: Primary-key id of the segment.
    Returns:
        Average sales in millions USD.
    """

    return _segment_average_sales_over_years(segment_id)


@_make_tool
def list_years_with_segment_sales_above(segment_id: int, threshold: float) -> List[int]:
    """Return years in which the segment's sales exceeded *threshold*.

    Args:
        segment_id: Primary-key id of the segment.
        threshold: Sales threshold (millions USD).
    Returns:
        List of fiscal years (ints) meeting the criterion.
    """

    return _list_years_with_segment_sales_above(segment_id, threshold)


# ---------------------------------------------------------------------------
# Public export consumed by `agent_runner.py`                                 
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_segment_names,
    search_segment_by_keyword,
    get_segment_id,
    get_segment_sales,
    list_business_units_in_segment,
    get_business_unit_id,
    get_business_unit_sales,
    calculate_percentage,
    segment_average_sales_over_years,
    list_years_with_segment_sales_above,
]
