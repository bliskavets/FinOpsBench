from __future__ import annotations

"""tool_proxy.py
-----------------
This file exposes *smolagents*-compatible Tool objects that wrap the helper
functions defined in ``tools_augmented.py``.  The list of exposed tools is
made available via the top-level constant ``TOOLS`` so that external runners
(e.g. ``agent_runner.py``) can import and pass them to a ``ToolCallingAgent``.

Every wrapper’s sole purpose is to attach the ``@tool`` decorator which turns
an ordinary Python function into a structured Tool object (with JSON-schema
signatures) understood by *smolagents*.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_plan_ids,
    get_plan_name,
    get_issued_securities,
    get_remaining_authorised_securities,
    aggregate_issued_across_plans,
    aggregate_remaining_across_plans,
    get_weighted_avg_exercise_price,
    list_historic_issuance_events,
    get_totals_for_approved_plans,
)

###############################################################################
# Thin wrappers – attach the @_make_tool decorator so smolagents can introspect
###############################################################################


@_make_tool
def list_plan_ids_tool(only_approved: Optional[bool] = None) -> List[int]:
    """Return the identifiers of equity-compensation plans.

    Args:
        only_approved: If ``True`` only plans approved by security-holders are
            returned; if ``False`` only unapproved plans; if ``None`` no
            approval filter is applied.

    Returns:
        A list of integer ``plan_id`` values.
    """

    return list_plan_ids(only_approved)


@_make_tool
def get_plan_name_tool(plan_id: int) -> str:
    """Return the human-readable name of a plan.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Plan name as a string.
    """

    return get_plan_name(plan_id)


@_make_tool
def get_issued_securities_tool(plan_id: int) -> int:
    """Return the number of issued / outstanding securities for a plan.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Count of issued securities.
    """

    return get_issued_securities(plan_id)


@_make_tool
def get_remaining_authorised_securities_tool(plan_id: int) -> int:
    """Return the number of authorised but *not yet issued* securities.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Count of remaining authorised securities.
    """

    return get_remaining_authorised_securities(plan_id)


@_make_tool
def aggregate_issued_across_plans_tool(plan_ids: List[int]) -> int:
    """Return the aggregated issued amount across several plans.

    Args:
        plan_ids: List of plan identifiers.

    Returns:
        Sum of issued securities for the given plans.
    """

    return aggregate_issued_across_plans(plan_ids)


@_make_tool
def aggregate_remaining_across_plans_tool(plan_ids: List[int]) -> int:
    """Return the aggregated authorised-but-unissued amount across plans.

    Args:
        plan_ids: List of plan identifiers.

    Returns:
        Sum of remaining authorised securities for the given plans.
    """

    return aggregate_remaining_across_plans(plan_ids)


@_make_tool
def get_weighted_avg_exercise_price_tool(plan_id: int) -> float:
    """Return the weighted-average exercise price (decoy / not required).

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Weighted-average exercise price.
    """

    return get_weighted_avg_exercise_price(plan_id)


@_make_tool
def list_historic_issuance_events_tool(plan_id: int) -> List[Dict[str, Any]]:
    """Return historic issuance events for a plan (decoy / not required).

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        List of dicts each with ``tx_date`` and ``qty`` keys.
    """

    return list_historic_issuance_events(plan_id)


@_make_tool
def get_totals_for_approved_plans_tool() -> Dict[str, int]:
    """Return aggregate issued & remaining figures for approved plans.

    Returns:
        Dict with keys ``"issued"`` and ``"remaining"``.
    """

    return get_totals_for_approved_plans()


###############################################################################
# Public export – the runner imports this constant
###############################################################################

TOOLS = [
    list_plan_ids_tool,
    get_plan_name_tool,
    get_issued_securities_tool,
    get_remaining_authorised_securities_tool,
    aggregate_issued_across_plans_tool,
    aggregate_remaining_across_plans_tool,
    get_weighted_avg_exercise_price_tool,
    list_historic_issuance_events_tool,
    get_totals_for_approved_plans_tool,
]
