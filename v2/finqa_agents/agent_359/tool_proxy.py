from __future__ import annotations

"""
tool_proxy.py
-------------
Wrap the public helpers exposed in *tools_augmented.py* with the
`@tool` decorator from HuggingFace's *smolagents* package so they can be
consumed by `agent_runner.py`.

Only **six** tools are required – four for the optimal reasoning path
and two extra "noise" helpers that appear in the system-prompt’s tool
manifest.  We expose them all so the agent’s view of the world matches
the declared capabilities.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_issuances_by_year,
    get_notes_for_issuance,
    get_coupon_rate,
    compute_yearly_interest,
    list_all_call_schedules,  # distraction
    list_all_coupons,         # distraction
)

###############################################################################
# Primary tools – actually needed to solve the task
###############################################################################


@_make_tool
def list_issuances_by_year_tool(year: int) -> List[Dict]:
    """Return every debt issuance that occurred in the given calendar *year*.

    Args:
        year: Calendar year (e.g., ``2016``).
    Returns:
        A list of dictionaries with keys ``id, issuance_date, description``.
    """

    return list_issuances_by_year(year)


@_make_tool
def get_notes_for_issuance_tool(issuance_id: int) -> List[Dict]:
    """Given an *issuance_id*, return all associated notes.

    Args:
        issuance_id: Primary-key of the issuance of interest.
    Returns:
        A list of dictionaries with keys
        ``id, issuance_id, principal_mn, coupon_id, term_years, note_type``.
    """

    return get_notes_for_issuance(issuance_id)


@_make_tool
def get_coupon_rate_tool(coupon_id: int) -> float:
    """Return the coupon percentage for the specified *coupon_id*.

    Args:
        coupon_id: Foreign-key found in ``notes`` table.
    Returns:
        Coupon rate expressed as a float (e.g., ``3.25`` represents 3.25 %).
    """

    return get_coupon_rate(coupon_id)


@_make_tool
def compute_yearly_interest_tool(principal_mn: float, coupon_rate_pct: float) -> float:
    """Compute yearly interest expense (in millions of USD).

    Args:
        principal_mn: Principal amount in **millions** of USD.
        coupon_rate_pct: Coupon rate expressed in percentage points.
    Returns:
        Yearly interest expense, also in millions of USD.
    """

    return compute_yearly_interest(principal_mn, coupon_rate_pct)

###############################################################################
# Distraction helpers – included for completeness / parity with prompt
###############################################################################


@_make_tool
def list_all_call_schedules_tool() -> List[Dict]:
    """Dump the entire call-schedule table (mostly irrelevant noise)."""

    return list_all_call_schedules()


@_make_tool
def list_all_coupons_tool() -> List[Dict]:
    """Return every coupon definition stored in the database."""

    return list_all_coupons()

###############################################################################
# Aggregate – the list imported by *agent_runner.py*
###############################################################################

TOOLS = [
    list_issuances_by_year_tool,
    get_notes_for_issuance_tool,
    get_coupon_rate_tool,
    compute_yearly_interest_tool,
    list_all_call_schedules_tool,  # noise
    list_all_coupons_tool,         # noise
]
