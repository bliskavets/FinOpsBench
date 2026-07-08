from __future__ import annotations

"""Tool-proxy module exposing finance-domain helpers to *smolagents*.

`agent_runner.py` imports the variable ``TOOLS`` from this file and feeds it
into ``ToolCallingAgent``.  Therefore every element of ``TOOLS`` **must** be a
callable that has been decorated with ``smolagents.tools.tool`` so that it is
converted into a fully-featured *smolagents* ``Tool`` object.

The low-level business logic lives in *tools_augmented.py*.  Here we provide
thin wrappers around those functions that (1) contain an LLM-friendly
docstring with proper parameter / return-value descriptions so that
*smolagents* can derive a JSON schema, and (2) forward the call unchanged to
the underlying implementation.
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic imports (actual work) ---------------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_merger_id,
    list_instruments_for_merger,
    get_instrument_info,
    list_coupon_ids,
    get_coupon_details,
    compute_annual_interest,
    list_hedge_positions,
    list_all_mergers,
)

###############################################################################
# Tool wrappers – exposed to the LLM                                          #
###############################################################################


@_make_tool
def get_merger_id_tool(merger_name: str) -> Optional[int]:
    """Return the unique database id of a merger.

    Args:
        merger_name: Human-readable merger name (case-insensitive), e.g.
            ``"Certegy"``.

    Returns:
        The primary-key *int* id of the merger or ``None`` if the name is not
        present in the database.
    """

    return get_merger_id(merger_name)


@_make_tool
def list_instruments_for_merger_tool(merger_id: int) -> List[int]:
    """List instrument identifiers that originate from a merger.

    Args:
        merger_id: Primary-key id returned by :func:`get_merger_id_tool`.

    Returns:
        A list of integer instrument ids linked to the supplied ``merger_id``.
    """

    return list_instruments_for_merger(merger_id)


@_make_tool
def get_instrument_info_tool(instrument_id: int) -> Dict[str, Any]:
    """Fetch core attributes of a debt instrument.

    Args:
        instrument_id: Instrument id obtained via
            :func:`list_instruments_for_merger_tool`.

    Returns:
        A dictionary with the following keys:
            • ``principal_musd`` – float, principal in *millions* of USD;
            • ``maturity_year``  – int, final maturity year;
            • ``payment_freq``   – str, coupon payment frequency;
            • ``description``    – str, textual description.
    """

    return get_instrument_info(instrument_id)


@_make_tool
def list_coupon_ids_tool(instrument_id: int, coupon_type: Optional[str] = None) -> List[int]:
    """Return ids of coupon-schedule rows linked to an instrument.

    Args:
        instrument_id: Debt instrument id.
        coupon_type: Optional filter – either ``"fixed"`` or ``"floating"``.
            If omitted, *all* coupon rows for the instrument are returned.

    Returns:
        A list of integer coupon-row ids that satisfy the filter criteria.
    """

    return list_coupon_ids(instrument_id, coupon_type)


@_make_tool
def get_coupon_details_tool(coupon_id: int) -> Dict[str, Any]:
    """Retrieve detailed information for a single coupon row.

    Args:
        coupon_id: Primary-key identifier of the coupon row whose details are
            requested.

    Returns:
        A dictionary containing:
            • ``rate_percent`` – float, annual coupon rate expressed in %;
            • ``start_year``   – int, first fiscal year the coupon applies to;
            • ``end_year``     – int, last fiscal year the coupon applies to;
            • ``type``         – str, either ``"fixed"`` or ``"floating"``.
    """

    return get_coupon_details(coupon_id)


@_make_tool
def compute_annual_interest_tool(principal_musd: float, coupon_percent: float) -> float:
    """Compute yearly interest expense for a debt instrument.

    Args:
        principal_musd: Principal amount expressed in millions of USD.
        coupon_percent: Annual coupon rate expressed in percent (e.g. 4.75).

    Returns:
        The interest expense for one full fiscal year, rounded to two decimal
        places and expressed in millions of USD.
    """

    return compute_annual_interest(principal_musd, coupon_percent)


# ------------------------------- Extras / Noise -----------------------------


@_make_tool
def list_hedge_positions_tool(instrument_id: int) -> List[Dict[str, Any]]:
    """Return derivative hedge contracts tied to an instrument.

    Args:
        instrument_id: Debt instrument id.

    Returns:
        A list of dictionaries describing the derivative hedge positions.  This
        information is *not* required to answer the main question and is
        provided merely as a distraction.
    """

    return list_hedge_positions(instrument_id)


@_make_tool
def list_all_mergers_tool() -> List[str]:
    """Alphabetically list the names of all mergers in the database.

    Returns:
        A list containing the human-readable names of all mergers present in
        the synthetic finance database.
    """

    return list_all_mergers()


###############################################################################
# Registry consumed by *agent_runner.py*                                      #
###############################################################################

TOOLS = [
    get_merger_id_tool,
    list_instruments_for_merger_tool,
    get_instrument_info_tool,
    list_coupon_ids_tool,
    get_coupon_details_tool,
    compute_annual_interest_tool,
    list_hedge_positions_tool,
    list_all_mergers_tool,
]
