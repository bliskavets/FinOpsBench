from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Wrap the raw helper functions that live in *tools_augmented.py* with
`@_make_tool` so that the *smolagents* runtime (used by ``agent_runner.py``)
can discover and call them.

The **only** public symbol that ``agent_runner.py`` relies on is ``TOOLS`` – a
list that contains the decorated tool-callables.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore – provided at runtime

# ---------------------------------------------------------------------------
#  Low-level domain helpers that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_business_segments,
    get_segment_id_by_name,
    list_fiscal_years_for_segment,
    get_operating_margin,
    get_net_sales,
    get_backlog,
    get_operating_margins_bulk,
    average,
    random_financial_tip,
)

###############################################################################
#                        Wrapping helpers as tools                           #
###############################################################################


@_make_tool
def list_business_segments_tool() -> List[str]:
    """Return the names of all business segments available in the database.

    Returns:
        Alphabetically-sorted list of business-segment names (e.g.
        ``["Aeronautics", "Missiles and Fire Control", ...]``).
    """

    return list_business_segments()


@_make_tool
def get_segment_id_by_name_tool(segment_name: str) -> int:  # noqa: D401
    """Map a human-readable *segment_name* to its internal numeric ID.

    Args:
        segment_name: Exact name obtained from ``list_business_segments_tool``.

    Returns:
        Integer ``segment_id`` used as the primary key within the DB.
    """

    return get_segment_id_by_name(segment_name)


@_make_tool
def list_fiscal_years_for_segment_tool(
    segment_id: int,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[int]:
    """List fiscal years that have data for the given *segment_id*.

    Args:
        segment_id: Numeric identifier returned by
            ``get_segment_id_by_name_tool``.
        start_year: Optional inclusive lower bound.
        end_year:   Optional inclusive upper bound.

    Returns:
        Ascending list of integer fiscal years.
    """

    return list_fiscal_years_for_segment(segment_id, start_year, end_year)


@_make_tool
def get_operating_margin_tool(segment_id: int, fiscal_year: int) -> float:
    """Fetch the operating-margin percentage for (*segment_id*, *fiscal_year*).

    Args:
        segment_id: Business-segment numeric identifier.
        fiscal_year: Year of interest (e.g. ``2013``).

    Returns:
        Operating margin expressed as a float percent (e.g. ``18.4``).
    """

    return get_operating_margin(segment_id, fiscal_year)


@_make_tool
def get_net_sales_tool(segment_id: int, fiscal_year: int) -> float:
    """Return net-sales figure (millions USD) for a given segment/year.

    Args:
        segment_id: Numeric segment identifier.
        fiscal_year: Fiscal year.

    Returns:
        Net sales in **millions** of USD.
    """

    return get_net_sales(segment_id, fiscal_year)


@_make_tool
def get_backlog_tool(segment_id: int, fiscal_year: int) -> float:
    """Return year-end backlog (millions USD) for a segment/year pair.

    Args:
        segment_id: Numeric segment identifier.
        fiscal_year: Fiscal year.

    Returns:
        Backlog in **millions** of USD.
    """

    return get_backlog(segment_id, fiscal_year)


@_make_tool
def get_operating_margins_bulk_tool(segment_id: int, years: List[int]) -> List[float]:
    """Convenience helper – returns operating margins for multiple years.

    Args:
        segment_id: Numeric segment identifier.
        years: List of fiscal years (e.g. ``[2011, 2012, 2013]``).

    Returns:
        List of operating-margin percentages in the same order as *years*.
    """

    return get_operating_margins_bulk(segment_id, years)


@_make_tool
def average_tool(values: List[float]) -> float:  # noqa: D401
    """Compute the arithmetic mean of *values*.

    Args:
        values: Non-empty list of numeric values.

    Returns:
        The average (float).
    """

    return average(values)


@_make_tool
def random_financial_tip_tool() -> str:
    """Return a random (and irrelevant) personal-finance tip.

    Returns:
        A short human-readable finance tip string.
    """

    return random_financial_tip()


###############################################################################
# Public export – list of all tool callables used by agent_runner.py          #
###############################################################################

TOOLS = [
    list_business_segments_tool,
    get_segment_id_by_name_tool,
    list_fiscal_years_for_segment_tool,
    get_operating_margin_tool,
    get_net_sales_tool,
    get_backlog_tool,
    get_operating_margins_bulk_tool,
    average_tool,
    random_financial_tip_tool,
]

__all__ = ["TOOLS"]