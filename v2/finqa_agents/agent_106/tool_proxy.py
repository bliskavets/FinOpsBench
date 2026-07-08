from __future__ import annotations

"""tool_proxy.py

This module exposes the *exact* set of callable tools that exist in
`tools_augmented.py` so they can be consumed by HuggingFace’s *smolagents*
`ToolCallingAgent` (see `agent_runner.py`).

Each original helper is wrapped with the `@tool` decorator which turns the
function into a `smolagents.Tool` instance containing the JSON-schema that the
LLM needs for structured tool calls.

Only very thin wrappers are created – the business logic continues to live in
`tools_augmented.py`.
"""

from typing import List, Optional

from tools_augmented import (
    find_segment_id,
    get_annual_metric,
    get_fx_effect_pct,
    calculate_absolute_fx,
    remove_fx_from_reported,
    list_regions_for_segment,
    get_quarterly_sales,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (needed for the minimal-step correct plan)
###############################################################################


@_make_tool
def find_segment_id_tool(segment_name: str) -> Optional[int]:
    """Translate a human-readable business-segment *name* into its numeric ID.

    Args:
        segment_name: The segment name exactly as it appears in the narrative
            (e.g. "Performance Coatings").

    Returns:
        The corresponding ``segment_id`` used internally in the database, or
        ``None`` if the name cannot be found.
    """

    return find_segment_id(segment_name)


@_make_tool
def get_annual_metric_tool(segment_id: int, year: int, metric: str = "net_sales") -> Optional[float]:
    """Fetch an annual financial *metric* for a given segment and year.

    Args:
        segment_id: Internal numeric identifier of the business segment.
        year: Fiscal year to query (e.g. 2008).
        metric: Name of the metric – default is "net_sales", but other values
            such as "segment_income" are also stored in the DB.

    Returns:
        The metric value in **millions of USD**, or ``None`` if no record
        exists.
    """

    return get_annual_metric(segment_id, year, metric)


@_make_tool
def get_fx_effect_pct_tool(
    segment_id: int,
    year: int,
    effect_basis: str = "prev_year_sales",
) -> Optional[float]:
    """Return the FX-translation impact as a decimal fraction.

    Args:
        segment_id: Internal numeric ID of the segment.
        year: Fiscal year whose reported figures include the FX impact.
        effect_basis: Defines how the percentage is calculated.  For this
            scenario we need "prev_year_sales" which expresses the impact as a
            percentage of the prior-year sales.  Defaults to that value.

    Returns:
        Decimal fraction of FX impact (*e.g.* 0.02 representing +2 %), or
        ``None`` if the database contains no matching row.
    """

    return get_fx_effect_pct(segment_id, year, effect_basis)


@_make_tool
def calculate_absolute_fx_tool(prev_year_sales_mil: float, fx_pct: float) -> float:
    """Convert an FX percentage into an absolute amount (millions of USD).

    Args:
        prev_year_sales_mil: The previous year’s sales value in millions.
        fx_pct: Decimal fraction representing FX impact (*e.g.* 0.02 for 2 %).

    Returns:
        Absolute FX contribution in millions of USD.
    """

    return calculate_absolute_fx(prev_year_sales_mil, fx_pct)


@_make_tool
def remove_fx_from_reported_tool(reported_sales_mil: float, fx_absolute_mil: float) -> float:
    """Subtract the FX contribution from a reported sales figure.

    Args:
        reported_sales_mil: Reported sales amount in millions of USD.
        fx_absolute_mil: Absolute FX component to be removed (millions).

    Returns:
        Sales figure with the FX effect excluded (millions of USD).
    """

    return remove_fx_from_reported(reported_sales_mil, fx_absolute_mil)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution
###############################################################################


@_make_tool
def list_regions_for_segment_tool(segment_name: str) -> List[str]:
    """List geographic regions that have sales data for the given segment.

    Args:
        segment_name: Human-readable segment name.

    Returns:
        A list of region strings.  These details are irrelevant to the target
        question but provide additional exploration paths for the LLM.
    """

    return list_regions_for_segment(segment_name)


@_make_tool
def get_quarterly_sales_tool(segment_name: str, year: int, quarter: int) -> Optional[float]:
    """Return quarterly sales for a segment (mainly a decoy).

    Args:
        segment_name: Human-readable name of the business segment.
        year: Fiscal year (e.g. 2008).
        quarter: Quarter number (1 to 4).

    Returns:
        Quarterly sales in millions of USD, or ``None`` if no data exists.
    """

    return get_quarterly_sales(segment_name, year, quarter)

###############################################################################
# Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    # Essential tools
    find_segment_id_tool,
    get_annual_metric_tool,
    get_fx_effect_pct_tool,
    calculate_absolute_fx_tool,
    remove_fx_from_reported_tool,
    # Decoys / extras
    list_regions_for_segment_tool,
    get_quarterly_sales_tool,
]
