from __future__ import annotations

"""tool_proxy.py – exposes the domain-specific helpers as *smolagents* tools

This file is imported by `agent_runner.py`.  It wraps the core helper
functions defined in `tools_augmented.py` with the `@_make_tool` decorator
from HuggingFace’s *smolagents* library and then collects the resulting tool
objects in the TOOLS list that `agent_runner.py` expects.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_compensation_plans,
    get_opening_non_vested_balance,
    get_yearly_event_total,
    get_reserved_shares,
    compute_percentage,
)

###############################################################################
# Wrappers – turn plain Python helpers into smolagents Tool objects
###############################################################################


@_make_tool
def list_compensation_plans_tool() -> List[str]:
    """Return the names of all equity-based compensation plans in the DB."""

    return list_compensation_plans()


@_make_tool
def get_opening_non_vested_balance_tool(plan_name: str, year: int) -> int:
    """Return the non-vested share balance **at the end of the prior year**.

    Args:
        plan_name: Exact compensation-plan name.
        year: Calendar year whose opening balance is requested (balance at
              *end* of the preceding year).
    Returns:
        Integer number of shares that were non-vested at that date.
    """

    return get_opening_non_vested_balance(plan_name, year)


@_make_tool
def get_yearly_event_total_tool(plan_name: str, year: int, event_type: str) -> int:
    """Aggregate shares for a specific event type within a calendar year.

    Args:
        plan_name: Exact plan name.
        year: Calendar year of interest (e.g. 2006).
        event_type: One of ``grant``, ``vest``, ``forfeit`` or any other code
                    stored in the `equity_events` table.
    Returns:
        Total shares (integer) for the requested event type in the year.
    """

    return get_yearly_event_total(plan_name, year, event_type)


@_make_tool
def get_reserved_shares_tool(plan_name: str, as_of_date: str) -> int:
    """Return shares reserved for future issuance under a plan on a date.

    Args:
        plan_name: Exact compensation-plan name.
        as_of_date: ISO date string (YYYY-MM-DD).  The function returns the
                    balance on *or immediately before* this date.
    Returns:
        Shares reserved (integer).
    """

    return get_reserved_shares(plan_name, as_of_date)


@_make_tool
def compute_percentage_tool(part: int, whole: int, precision: int = 1) -> str:
    """Compute ``part / whole × 100`` and format as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        precision: Decimal places to round to (default = 1).
    Returns:
        Formatted percentage string, e.g. ``"2.5%"``.
    """

    return compute_percentage(part, whole, precision)


###############################################################################
# Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    list_compensation_plans_tool,
    get_opening_non_vested_balance_tool,
    get_yearly_event_total_tool,
    get_reserved_shares_tool,
    compute_percentage_tool,
]
