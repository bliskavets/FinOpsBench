from __future__ import annotations

"""tool_proxy.py – Thin wrappers that expose the DB helper functions in
`tools_augmented.py` as *smolagents* compatible tools.

Each wrapper is decorated with ``@smolagents.tools.tool`` so that the
*smolagents* framework can automatically generate JSON-schema
specifications and call the underlying Python functions when the LLM
requests them.

The public symbol exported here is ``TOOLS`` – a list of the wrapped
callables.  The ``agent_runner.py`` script imports this list and feeds it
to the :class:`smolagents.ToolCallingAgent`.
"""

from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    compute_share_count_millions,
    convert_amount,
    get_company_id,
    get_dividend_component,
    get_event_id_by_date,
    list_company_events,
    latest_dividend_per_share,
    list_company_tickers,
)

###############################################################################
# Core tools that are necessary for solving the dividend question
###############################################################################


@_make_tool
def get_company_id_tool(name: str) -> Optional[int]:
    """Return the internal numeric *company_id* for a given company name.

    Args:
        name: The exact company name as stored in the database (e.g. "Humana").

    Returns:
        The integer company identifier, or ``None`` if the company is absent.
    """

    return get_company_id(name)


@_make_tool
def list_company_events_tool(
    company_id: int, event_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """List corporate events for *company_id* (optionally filtered by type).

    Args:
        company_id: Numeric company identifier.
        event_type: Optional event type filter such as ``"DIVIDEND_DECLARATION"``.

    Returns:
        Chronologically-sorted list where each element contains keys
        ``id, event_type, event_date``.
    """

    return list_company_events(company_id, event_type)


@_make_tool
def get_event_id_by_date_tool(
    company_id: int,
    event_date: str,
    event_type: str = "DIVIDEND_DECLARATION",
) -> Optional[int]:
    """Fetch ``event_id`` matching *company_id*, *event_date* and *event_type*.

    Args:
        company_id: Numeric company identifier.
        event_date: ISO date string (``YYYY-MM-DD``).
        event_type: Event type, defaults to ``"DIVIDEND_DECLARATION"``.

    Returns:
        Integer ``event_id`` or ``None`` if no event matches the criteria.
    """

    return get_event_id_by_date(company_id, event_date, event_type)


@_make_tool
def get_dividend_component_tool(
    event_id: int, component_type: str
) -> Optional[Tuple[float, str]]:
    """Retrieve a dividend component value and its unit.

    Args:
        event_id: Identifier of the dividend declaration event.
        component_type: Either ``"PER_SHARE"`` or ``"TOTAL"``.

    Returns:
        ``(amount, unit)`` tuple or ``None`` if not found.
    """

    return get_dividend_component(event_id, component_type)


@_make_tool
def convert_amount_tool(
    amount: float, unit: str, target_unit: str = "USD"
) -> float:
    """Convert a monetary figure between supported currency/unit scales.

    Args:
        amount: Numeric amount.
        unit: Current unit (e.g. ``"USD_MILLIONS"``).
        target_unit: Desired unit, defaulting to plain ``"USD"``.

    Returns:
        The converted amount expressed in *target_unit*.
    """

    return convert_amount(amount, unit, target_unit)


@_make_tool
def compute_share_count_millions_tool(
    total_usd: float, per_share_usd: float
) -> float:
    """Compute outstanding share count (in millions) given dividend figures.

    Args:
        total_usd: Aggregate dividend amount in USD.
        per_share_usd: Dividend per share in USD.

    Returns:
        The implied number of shares, expressed **in millions**.
    """

    return compute_share_count_millions(total_usd, per_share_usd)

###############################################################################
# Supplemental / distractor tools – not needed for the optimal reasoning path
###############################################################################


@_make_tool
def list_company_tickers_tool() -> List[Tuple[int, str, str]]:
    """Return a list of all companies with their tickers.

    Returns:
        List of tuples ``(company_id, company_name, ticker)``.
    """

    return list_company_tickers()


@_make_tool
def latest_dividend_per_share_tool(company_id: int) -> Optional[float]:
    """Return the most recent per-share dividend (USD) for the given company.

    Args:
        company_id: Numeric identifier of the company.

    Returns:
        Latest per-share dividend amount, or ``None`` if unavailable.
    """

    return latest_dividend_per_share(company_id)

###############################################################################
# Public export consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core tools
    get_company_id_tool,
    list_company_events_tool,
    get_event_id_by_date_tool,
    get_dividend_component_tool,
    convert_amount_tool,
    compute_share_count_millions_tool,
    # Extras / decoys
    list_company_tickers_tool,
    latest_dividend_per_share_tool,
]
