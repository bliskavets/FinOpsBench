from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Bridge layer between *tools_augmented.py* (raw domain helpers) and
*smolagents*.  This file wraps each public helper from the augmented toolset
with the `@_make_tool` decorator so that they become first-class *smolagents*
`Tool` objects.  The resulting wrappers are collected into the `TOOLS` list
which is imported by `agent_runner.py`.

The wrappers do **not** add any new logic – they merely expose richer
DocStrings that give the LLM extra context and allow *smolagents* to generate
the JSON schemas required for function-calling models.
"""

from typing import Dict, List

from tools_augmented import (
    list_fiscal_years,
    list_business_segments,
    get_leased_floor_space_by_segment,
    get_total_floor_space_by_segment,
    aggregate_sum,
    compute_percentage,
    # Decoy / distraction helpers – not needed for the optimal plan
    get_owned_floor_space_by_segment,
    get_government_owned_space_by_segment,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (required for the canonical solution)                            #
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all distinct fiscal years available in the SQLite database.

    Args:
        None
    Returns:
        A list of fiscal years (e.g., ``[2009, 2010, 2011]``) sorted in
        ascending order.
    """
    return list_fiscal_years()


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of all business segments that contain *any* data.

    Segments whose *total* square-footage equals zero in **all** years are
    filtered out by default, so the returned list represents active / relevant
    segments only.

    Args:
        None
    Returns:
        A list of segment names as strings.
    """
    return list_business_segments()


@_make_tool
def get_leased_by_segment_tool(year: int) -> Dict[str, float]:
    """Retrieve leased square-footage for each segment for the given *year*.

    Args:
        year: Fiscal year of interest (e.g., ``2010``).
    Returns:
        Mapping ``{segment_name: leased_sq_ft}`` where the values are floats
        representing **millions of square feet**.
    """
    return get_leased_floor_space_by_segment(year)


@_make_tool
def get_total_by_segment_tool(year: int) -> Dict[str, float]:
    """Retrieve total square-footage for each segment for the given *year*.

    Args:
        year: Fiscal year of interest.
    Returns:
        Mapping ``{segment_name: total_sq_ft}`` (floats, millions of sq-ft).
    """
    return get_total_floor_space_by_segment(year)


@_make_tool
def aggregate_sum_tool(values: List[float]) -> float:
    """Return the arithmetic sum of the supplied *values*.

    Args:
        values: List of numbers to be added together.
    Returns:
        Sum of ``values`` as a float.
    """
    return aggregate_sum(values)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, rounded: bool = True) -> float:
    """Compute ``(numerator / denominator) * 100``.

    Args:
        numerator: Dividend in the percentage calculation.
        denominator: Divisor – must not be zero.
        rounded: If ``True`` (default) the result is rounded to the nearest
            whole percent.
    Returns:
        Percentage value as ``float`` (rounded when requested).
    """
    return compute_percentage(numerator, denominator, rounded)

###############################################################################
# Decoy / distraction tools – not required for optimal reasoning path         #
###############################################################################

@_make_tool
def get_owned_by_segment_tool(year: int) -> Dict[str, float]:
    """Return *owned* square-footage per segment for the given year (decoy).

    Args:
        year: Fiscal year.
    Returns:
        Mapping ``{segment_name: owned_sq_ft}``.
    """
    return get_owned_floor_space_by_segment(year)


@_make_tool
def get_gov_owned_by_segment_tool(year: int) -> Dict[str, float]:
    """Return government-owned square-footage per segment for the given year.

    Primarily included as a distraction – unnecessary for answering the target
    question but available for completeness.

    Args:
        year: Fiscal year.
    Returns:
        Mapping ``{segment_name: government_owned_sq_ft}``.
    """
    return get_government_owned_space_by_segment(year)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    list_business_segments_tool,
    get_leased_by_segment_tool,
    get_total_by_segment_tool,
    aggregate_sum_tool,
    compute_percentage_tool,
    # Decoys
    get_owned_by_segment_tool,
    get_gov_owned_by_segment_tool,
]
