from __future__ import annotations

"""tool_proxy.py – exposes database-helper functions from tools_augmented.py
as *smolagents* tools.  Each wrapper is decorated with
``@smolagents.tools.tool`` so that the library can auto-generate the JSON
schemas needed for function calling.

The wrapper docstrings follow the formatting guidelines required by
*smolagents* – every argument is explicitly documented under an ``Args:``
section and the return value is described under ``Returns:``.  Finally, a
public list named ``TOOLS`` aggregates the wrapped callables so that
agent_runner.py can import and pass them to the ToolCallingAgent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    fetch_shareholder_return_event_ids,
    get_event_subcategory,
    get_cash_total_for_event_direction,
    list_event_ids_for_year,
    fetch_operational_event_ids,
    get_sum_cash_outflows_for_year,
)

###############################################################################
# Primary tools (required for the optimal solution)
###############################################################################


@_make_tool
def fetch_shareholder_return_event_ids_tool(year: int) -> List[int]:
    """Return identifiers of *shareholder-return* events in a given year.

    Args:
        year: Calendar year (e.g. ``2012``) whose *shareholder_return* events
            should be listed.

    Returns:
        A list of integer IDs whose corresponding rows in the
        ``financial_events`` table have ``category = 'shareholder_return'`` for
        the specified year.
    """

    return fetch_shareholder_return_event_ids(year)


@_make_tool
def get_event_subcategory_tool(event_id: int) -> str:
    """Return the *subcategory* label stored for an event.

    Args:
        event_id: Primary-key identifier of a row in ``financial_events``.

    Returns:
        The textual sub-category associated with the event – for example,
        ``'dividends'`` or ``'share_repurchases'``.
    """

    return get_event_subcategory(event_id)


@_make_tool
def get_cash_total_for_event_direction_tool(event_id: int, direction: str = "outflow") -> float:
    """Return the signed cash total for an event filtered by *direction*.

    Args:
        event_id: Identifier of the event whose cash transactions are queried.
        direction: Either ``'outflow'`` (cash leaving the company – negative)
            or ``'inflow'`` (cash entering – positive).  Defaults to
            ``'outflow'``.

    Returns:
        A *signed* float representing the aggregate cash amount (in millions
        of USD) for the chosen direction.  Outflows are returned as negative
        values; inflows as positive ones.
    """

    return get_cash_total_for_event_direction(event_id, direction=direction)

###############################################################################
# Supplementary / distraction tools – not strictly required for the answer
###############################################################################


@_make_tool
def list_event_ids_for_year_tool(year: int) -> List[int]:
    """Return *all* event IDs recorded for the specified year, any category.

    Args:
        year: Calendar year to query.

    Returns:
        A list containing the IDs of every event stored in the database for
        that year irrespective of category.
    """

    return list_event_ids_for_year(year)


@_make_tool
def fetch_operational_event_ids_tool(year: int) -> List[int]:
    """Return identifiers of events whose category is ``'operation'``.

    Args:
        year: Calendar year to query (e.g. ``2012``).

    Returns:
        A list of integer IDs for events classified as *operational* in the
        requested year.
    """

    return fetch_operational_event_ids(year)


@_make_tool
def get_sum_cash_outflows_for_year_tool(year: int) -> float:
    """Return the aggregated cash *outflows* across **all** events in a year.

    Args:
        year: Calendar year (e.g. ``2012``) to aggregate over.

    Returns:
        The signed sum (negative) of every cash outflow recorded in the chosen
        year, expressed in millions of USD.
    """

    return get_sum_cash_outflows_for_year(year)

###############################################################################
# Public list imported by agent_runner.py
###############################################################################

TOOLS = [
    fetch_shareholder_return_event_ids_tool,
    get_event_subcategory_tool,
    get_cash_total_for_event_direction_tool,
    list_event_ids_for_year_tool,
    fetch_operational_event_ids_tool,
    get_sum_cash_outflows_for_year_tool,
]
