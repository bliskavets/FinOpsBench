"""tool_proxy.py
~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in ``tools_augmented.py``
as *smolagents* compatible tools.  Each wrapper simply calls through to the
underlying implementation but provides a fully-fledged docstring so that
*smolagents* can auto-generate a JSON schema without errors.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Import the smolagents tool decorator – fall back to a no-op when the package
# is absent (e.g. in some offline CI environments).  This mirrors the pattern
# used elsewhere in the repository and keeps the module importable regardless
# of the runtime.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – real evaluation env provides it

    def _make_tool(fn):  # type: ignore
        """Fallback replacement that simply returns *fn* unchanged."""
        return fn

# ---------------------------------------------------------------------------
# Bring in the real business logic.
# ---------------------------------------------------------------------------
from typing import List

from tools_augmented import (
    convert_readable_date_to_iso,
    resolve_ticker_to_instrument_id,
    get_calendar_date_id,
    get_closing_price,
    get_holders_of_record,
    compute_market_cap,
    get_dividend_amount,
    list_corporate_events,
)

###############################################################################
# Core tool wrappers – these are required for the optimal reasoning chain.
###############################################################################


@_make_tool
def convert_readable_date_to_iso_tool(date_text: str) -> str:
    """Convert a long-form date such as “March 28, 2005” into ISO format.

    Args:
        date_text: Date expressed in plain English (e.g. "March 28, 2005").
    Returns:
        ISO date string in the form ``YYYY-MM-DD``.
    """

    return convert_readable_date_to_iso(date_text)


@_make_tool
def resolve_ticker_to_instrument_id_tool(ticker: str) -> int:
    """Resolve a stock ticker to its internal *instrument_id*.

    Args:
        ticker: Stock symbol such as ``"CMKTX"``.
    Returns:
        Integer primary key of the instrument inside the database.
    """

    return resolve_ticker_to_instrument_id(ticker)


@_make_tool
def get_calendar_date_id_tool(iso_date: str) -> int:
    """Translate an ISO date into the database’s calendar ``date_id``.

    Args:
        iso_date: Date in ISO format (``YYYY-MM-DD``).
    Returns:
        Integer primary key from the ``calendar_dates`` table.
    """

    return get_calendar_date_id(iso_date)


@_make_tool
def get_closing_price_tool(instrument_id: int, date_id: int) -> float:
    """Fetch the official closing price for an instrument on a given day.

    Args:
        instrument_id: ID obtained via ``resolve_ticker_to_instrument_id_tool``.
        date_id:       ID obtained via ``get_calendar_date_id_tool``.
    Returns:
        The closing price (USD) as a floating-point number.
    """

    return get_closing_price(instrument_id, date_id)


@_make_tool
def get_holders_of_record_tool(instrument_id: int, date_id: int) -> int:
    """Return the number of *holders of record* for the instrument and date.

    Args:
        instrument_id: As returned by ``resolve_ticker_to_instrument_id_tool``.
        date_id:       As returned by ``get_calendar_date_id_tool``.
    Returns:
        Count of holders of record (integer).
    """

    return get_holders_of_record(instrument_id, date_id)


@_make_tool
def compute_market_cap_tool(closing_price: float, holders_of_record: int) -> float:
    """Compute market capitalisation.

    Args:
        closing_price: Share price in USD.
        holders_of_record: Number of holders of record.
    Returns:
        Market capitalisation (USD) rounded to two decimal places.
    """

    return compute_market_cap(closing_price, holders_of_record)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal plan but
# exposed to mirror the tool list in *tools_augmented.py*.
###############################################################################


@_make_tool
def get_dividend_amount_tool(instrument_id: int, iso_date: str) -> float:
    """Return the cash dividend per share whose ex-date matches *iso_date*.

    Args:
        instrument_id: Internal ID of the instrument.
        iso_date:      Ex-date in ISO format (``YYYY-MM-DD``).
    Returns:
        Dividend amount in USD ( ``0.0`` if no dividend on that date ).
    """

    return get_dividend_amount(instrument_id, iso_date)


@_make_tool
def list_corporate_events_tool(instrument_id: int, start_iso: str, end_iso: str) -> List[str]:
    """List corporate event types within the specified date window.

    Args:
        instrument_id: Internal ID of the instrument.
        start_iso:     Start date (inclusive) in ISO format.
        end_iso:       End date (inclusive) in ISO format.
    Returns:
        A list of event type strings (e.g. ``["EARNINGS_RELEASE"]``).
    """

    return list_corporate_events(instrument_id, start_iso, end_iso)

# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    convert_readable_date_to_iso_tool,
    resolve_ticker_to_instrument_id_tool,
    get_calendar_date_id_tool,
    get_closing_price_tool,
    get_holders_of_record_tool,
    compute_market_cap_tool,
    get_dividend_amount_tool,
    list_corporate_events_tool,
]

__all__ = ["TOOLS"]