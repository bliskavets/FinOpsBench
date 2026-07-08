"""tool_proxy.py

Expose the full toolset defined in *tools_augmented.py* in a format that
HuggingFace's **smolagents** library understands.  Each helper is wrapped
with the @_make_tool decorator so that the agent built in *agent_runner.py*
can call them via the OpenAI function-calling interface.
"""
from __future__ import annotations

from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Import the *business-logic* helpers that actually talk to the SQLite DB.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_ids_between,
    get_period_label,
    get_period_date_range,
    get_repurchase_statistics,
    compute_cash_outflow,
    usd_to_millions,
    list_board_authorisations,
    get_total_authorised_amount,
)

# The decorator that converts an ordinary Python function into a smolagents
# Tool instance (adds JSON-schema etc.).
from smolagents.tools import tool as _make_tool

###############################################################################
# Wrappers – these are what the agent will actually see.
###############################################################################

@_make_tool
def list_period_ids_between_tool(start_date: str, end_date: str) -> List[int]:
    """Return *period_id*s that fall completely within the given date range.

    Args:
        start_date: Inclusive start date in ISO-8601 format (YYYY-MM-DD).
        end_date:   Inclusive end date in ISO-8601 format (YYYY-MM-DD).

    Returns:
        A list of integer identifiers ordered chronologically.
    """
    return list_period_ids_between(start_date, end_date)


@_make_tool
def get_period_label_tool(period_id: int) -> str:
    """Translate a *period_id* into its human-readable label.

    Args:
        period_id: Identifier obtained from ``list_period_ids_between_tool``.

    Returns:
        The descriptive label of the fiscal period.
    """
    return get_period_label(period_id)


@_make_tool
def get_period_date_range_tool(period_id: int) -> Tuple[str, str]:
    """Return ``(start_date, end_date)`` for the supplied period.

    Args:
        period_id: Identifier of the fiscal period.

    Returns:
        Tuple of ISO-8601 dates ``(start_date, end_date)``.
    """
    return get_period_date_range(period_id)


@_make_tool
def get_repurchase_statistics_tool(period_id: int) -> Dict[str, float]:
    """Fetch share-repurchase statistics for a given fiscal period.

    Args:
        period_id: Identifier of the fiscal period.

    Returns:
        Dict with keys ``shares_purchased`` (int) and ``average_price`` (float).
    """
    return get_repurchase_statistics(period_id)


@_make_tool
def compute_cash_outflow_tool(period_id: int) -> float:
    """Compute the cash spent (USD) during a fiscal period.

    Args:
        period_id: Identifier of the fiscal period.

    Returns:
        Cash outflow in US dollars.
    """
    return compute_cash_outflow(period_id)


@_make_tool
def usd_to_millions_tool(amount_usd: float) -> float:
    """Convert a dollar amount into *millions* of US dollars.

    Args:
        amount_usd: Amount expressed in US dollars.

    Returns:
        The amount expressed in millions.
    """
    return usd_to_millions(amount_usd)


# ---------------------------------------------------------------------------
# Supplementary / red-herring tools – present for completeness.
# ---------------------------------------------------------------------------

@_make_tool
def list_board_authorisations_tool() -> List[Tuple[str, float]]:
    """List all board-authorised repurchase programmes.

    Returns:
        A list of ``(board_date, authorised_amount_millions)`` tuples.
    """
    return list_board_authorisations()


@_make_tool
def get_total_authorised_amount_tool() -> float:
    """Return the aggregate repurchase capacity authorised by the board.

    Returns:
        Total authorised amount in millions of US dollars.
    """
    return get_total_authorised_amount()

###############################################################################
# The registry actually consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_period_ids_between_tool,
    get_period_label_tool,
    get_period_date_range_tool,
    get_repurchase_statistics_tool,
    compute_cash_outflow_tool,
    usd_to_millions_tool,
    # Distraction helpers
    list_board_authorisations_tool,
    get_total_authorised_amount_tool,
]
