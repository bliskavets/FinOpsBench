from __future__ import annotations

"""
tool_proxy.py
-------------
Exposes the helper functions in ``tools_augmented.py`` as *smolagents* tools
so that they can be consumed by ``agent_runner.py``.

Every wrapper below is decorated with ``@_make_tool``.  The docstrings are
written in a style that *smolagents* can successfully parse – each parameter
listed under an ``Args:`` block has an accompanying description.  This avoids
`DocstringParsingException` errors at import-time.
"""

from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain logic imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    compute_percentage_change,
    find_entity_id,
    get_latest_analyst_rating,
    get_quarterly_dividends,
    get_series_snapshot_value,
    list_series_for_entity,
)

###############################################################################
# Core tools                                                                  #
###############################################################################


@_make_tool
def find_entity_id_tool(entity_name: str) -> Optional[int]:
    """Return the internal ID of a company / index.

    Args:
        entity_name: Full (case-insensitive) name of the entity, e.g.
            ``"apple inc ."``.

    Returns:
        The numeric ID if the entity exists, otherwise ``None``.
    """

    return find_entity_id(entity_name)


@_make_tool
def list_series_for_entity_tool(
    entity_name: str, description_filter: Optional[str] = None
) -> List[Tuple[int, str]]:
    """List all investment series that belong to *entity_name*.

    Args:
        entity_name: Name of the company / index whose series we want to list.
        description_filter: Optional substring that must appear in the series
            description (case-insensitive).  For example, passing ``"5Y"``
            returns only five-year TSR series.

    Returns:
        A list of tuples ``(series_id, description)``.
    """

    return list_series_for_entity(entity_name, description_filter)


@_make_tool
def get_series_snapshot_value_tool(series_id: int, date_label: str) -> Optional[float]:
    """Fetch the numeric value for *series_id* at a given *date_label*.

    Args:
        series_id: Identifier obtained from ``list_series_for_entity``.
        date_label: Fiscal-year label such as ``"september2018"``.

    Returns:
        The snapshot value, or ``None`` if the record is absent.
    """

    return get_series_snapshot_value(series_id, date_label)


@_make_tool
def compute_percentage_change_tool(start_value: float, end_value: float) -> float:
    """Compute the cumulative percentage change between two numbers.

    Args:
        start_value: Starting numeric value (e.g. ``100``).
        end_value: Ending numeric value (e.g. ``359``).

    Returns:
        The percentage change, for example ``259.0`` for a move from 100 to
        359.
    """

    return compute_percentage_change(start_value, end_value)

###############################################################################
# Supplementary / distraction tools                                           #
###############################################################################


@_make_tool
def get_quarterly_dividends_tool(entity_name: str, start_date: str, end_date: str) -> List[Tuple[str, float]]:
    """Return dividend payments for *entity_name* in a date range.

    Args:
        entity_name: Company / index name (case-insensitive).
        start_date: Inclusive start date in the format ``YYYY-MM-DD``.
        end_date: Inclusive end date in the format ``YYYY-MM-DD``.

    Returns:
        A list of tuples ``(ex_date, amount)`` ordered chronologically.
    """

    return get_quarterly_dividends(entity_name, start_date, end_date)


@_make_tool
def get_latest_analyst_rating_tool(entity_name: str) -> Optional[Dict[str, Any]]:
    """Retrieve the most recent analyst rating for *entity_name*.

    Args:
        entity_name: Company / index name (case-insensitive).

    Returns:
        A dictionary with keys ``{"as_of", "rating", "price_target"}`` or
        ``None`` if no ratings are recorded.
    """

    return get_latest_analyst_rating(entity_name)

###############################################################################
# Public list of tool objects – imported by agent_runner.py                   #
###############################################################################

TOOLS = [
    find_entity_id_tool,
    list_series_for_entity_tool,
    get_series_snapshot_value_tool,
    compute_percentage_change_tool,
    get_quarterly_dividends_tool,  # distraction
    get_latest_analyst_rating_tool,  # distraction
]
