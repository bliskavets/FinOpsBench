from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
A thin compatibility layer that exposes the *domain* helper functions
implemented in tools_augmented.py as smolagents-compatible **tools**.

The file is imported by `agent_runner.py`, which expects a module-level
variable named `TOOLS` containing a list of callable objects that have been
wrapped with the `@smolagents.tools.tool` decorator (aliased here as
`@_make_tool`).

Nothing in this file contains business logic – each wrapper merely forwards
the call to its counterpart in `tools_augmented.py` and provides a
well-formed docstring so that *smolagents* can auto-generate the JSON schema
for tool invocation.
---------------------------------------------------------------------
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool  # decorator required by smolagents

# ---------------------------------------------------------------------------
# Import the underlying functions that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    describe_quarter_by_end_date as _describe_quarter_by_end_date,
    list_months_for_quarter as _list_months_for_quarter,
    total_shares_repurcased_for_month as _total_shares_repurcased_for_month,
    total_shares_repurcased_for_quarter as _total_shares_repurcased_for_quarter,
    floor_average as _floor_average,
    list_dividend_payments_between as _list_dividend_payments_between,
)

###############################################################################
#                         Wrapper functions (TOOLS)                          #
###############################################################################

@_make_tool
def describe_quarter_by_end_date(end_date: str) -> Dict[str, Any] | None:  # type: ignore[override]
    """Return information about a fiscal quarter that ends on *end_date*.

    Args:
        end_date: Quarter end-date as an ISO string – e.g. "2016-12-31".

    Returns:
        A dictionary with keys ``id``, ``label``, ``start_date`` and
        ``end_date`` describing the quarter, or *None* if the date is not
        found in the database.
    """
    return _describe_quarter_by_end_date(end_date)


@_make_tool
def list_months_for_quarter(quarter_id: int) -> List[Dict[str, Any]]:
    """List fiscal months that belong to the given *quarter*.

    Args:
        quarter_id: Primary-key identifier of the fiscal quarter – obtained
            via ``describe_quarter_by_end_date``.

    Returns:
        A chronological list where each element is a dict with keys
        ``id``, ``label``, ``start_date`` and ``end_date``.
    """
    return _list_months_for_quarter(quarter_id)


@_make_tool
def total_shares_repurcased_for_month(month_id: int) -> int:
    """Return the *total* number of shares repurchased during a fiscal month.

    Args:
        month_id: Primary-key id of the fiscal month.

    Returns:
        Total shares repurchased in that month (integer, 0 if none).
    """
    return _total_shares_repurcased_for_month(month_id)


@_make_tool
def total_shares_repurcased_for_quarter(quarter_id: int) -> int:
    """Return the aggregate repurchases across all months in a quarter.

    Args:
        quarter_id: Primary-key id of the fiscal quarter.

    Returns:
        Total shares repurchased in the quarter.
    """
    return _total_shares_repurcased_for_quarter(quarter_id)


@_make_tool
def floor_average(int_list: List[int]) -> Optional[int]:
    """Compute the floor-division average of a list of integers.

    Args:
        int_list: List of integer values.

    Returns:
        ``sum(int_list) // len(int_list)`` or *None* if the list is empty.
    """
    return _floor_average(int_list)


# ---------------------------------------------------------------------------
# Distraction / supplementary tool – not required for the optimal plan
# ---------------------------------------------------------------------------
@_make_tool
def list_dividend_payments_between(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """Return dividend-payment rows whose *record_date* falls in a range.

    Args:
        start_date: Inclusive lower bound for ``record_date`` (YYYY-MM-DD).
        end_date:   Inclusive upper bound for ``record_date`` (YYYY-MM-DD).

    Returns:
        A list of dictionaries with keys ``record_date``, ``payment_date`` and
        ``cash_amount``.  This information is irrelevant to the main task and
        serves as a potential distraction for the LLM agent.
    """
    return _list_dividend_payments_between(start_date, end_date)


# ---------------------------------------------------------------------------
# The list that agent_runner.py expects to import
# ---------------------------------------------------------------------------
TOOLS = [
    describe_quarter_by_end_date,
    list_months_for_quarter,
    total_shares_repurcased_for_month,
    total_shares_repurcased_for_quarter,
    floor_average,
    list_dividend_payments_between,  # decoy – included for completeness
]

__all__ = ["TOOLS"]