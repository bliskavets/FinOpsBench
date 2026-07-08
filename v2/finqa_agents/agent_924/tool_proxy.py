from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions implemented in *tools_augmented.py*
as *smolagents* tools.  The list `TOOLS` is imported by *agent_runner.py* and
therefore **must** contain *only* objects returned by the `@smolagents.tools.tool`
decorator.

Important – smolagents parses each function’s docstring to build the JSON schema
that powers tool-calling.  Every parameter **must** be documented or the
registration will fail.  All docstrings below therefore include explicit
*Args* / *Returns* sections.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (no LLM magic here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_reported_net_income_millions,
    compute_net_income_change,
    list_events_for_year,
    get_event_id_by_exact_name,
    list_impacts_for_event,
    get_single_impact_amount,
)

###############################################################################
# Wrap helpers with @_make_tool                                                #
###############################################################################


@_make_tool
def get_reported_net_income_millions_tool(year: int) -> Optional[float]:
    """Return the company’s reported net-income figure for a single year.

    Args:
        year: Four-digit fiscal year (e.g. ``2011``).

    Returns:
        The net-income value **in millions of USD** or ``None`` if the year is
        not found in the database.
    """

    return get_reported_net_income_millions(year)


@_make_tool
def compute_net_income_change_tool(from_year: int, to_year: int) -> Optional[float]:
    """Calculate the change in net income between two fiscal years.

    Args:
        from_year: The *earlier* fiscal year.
        to_year:   The *later* fiscal year.

    Returns:
        ``to_year − from_year`` expressed **in millions of USD**, or ``None`` if
        either yearly figure is unavailable.
    """

    return compute_net_income_change(from_year, to_year)


@_make_tool
def list_events_for_year_tool(year: int) -> List[Dict[str, Any]]:
    """List all corporate events that occurred in a given fiscal year.

    Args:
        year: Four-digit fiscal year whose events should be listed.

    Returns:
        A list of dictionaries.  Each dictionary contains the keys
        ``event_id``, ``name``, and ``category``.
    """

    return list_events_for_year(year)


@_make_tool
def get_event_id_by_exact_name_tool(name: str) -> Optional[int]:
    """Look up a single event by its *exact* name (case-insensitive).

    Args:
        name: The full event name to match.

    Returns:
        The integer ``event_id`` if a match is found; otherwise ``None``.
    """

    return get_event_id_by_exact_name(name)


@_make_tool
def list_impacts_for_event_tool(event_id: int) -> List[Dict[str, Any]]:
    """Retrieve every recorded financial impact for a specified event.

    Args:
        event_id: The unique identifier of the event whose impacts are needed.

    Returns:
        A list of dictionaries.  Each dictionary has keys ``impact_type`` and
        ``amount`` (millions of USD).
    """

    return list_impacts_for_event(event_id)


@_make_tool
def get_single_impact_amount_tool(event_id: int, impact_type: str) -> Optional[float]:
    """Return the monetary amount for one *impact_type* within an event.

    Args:
        event_id: Unique identifier of the event.
        impact_type: Impact label to retrieve (e.g. ``"income_tax_benefit"``).

    Returns:
        The impact amount in **millions of USD**, or ``None`` if the specified
        impact type does not exist for this event.
    """

    return get_single_impact_amount(event_id, impact_type)


###############################################################################
# Public object consumed by *agent_runner.py*                                 #
###############################################################################

TOOLS = [
    get_reported_net_income_millions_tool,
    compute_net_income_change_tool,
    list_events_for_year_tool,
    get_event_id_by_exact_name_tool,
    list_impacts_for_event_tool,
    get_single_impact_amount_tool,
]

__all__ = ["TOOLS"]
