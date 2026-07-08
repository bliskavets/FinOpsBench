from __future__ import annotations

"""tool_proxy.py – glue-layer that exposes the *tools_augmented.py* public
functions to the *smolagents* runtime used by agent_runner.py.

Every wrapper below is decorated with `@smolagents.tools.tool`, which turns the
plain Python call-able into a Tool object that an LLM-powered agent can invoke
via the standard tool-calling protocol.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Core business-logic functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    get_plan_id,
    get_plan_aliases,
    get_share_metric,
    get_latest_share_metric,
    get_total_shares,
    get_latest_outstanding_shares,
    list_phantom_share_plans,
    get_inception_year,
)

###############################################################################
#                            ──  Wrapper tools  ──                            #
###############################################################################


@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """Return the canonical names of every incentive plan recorded.

    Returns:
        A list of plan names sorted alphabetically.
    """

    return list_all_plan_names()


@_make_tool
def get_plan_id_tool(plan_name: str) -> Optional[int]:
    """Translate an incentive *plan name* to its internal numeric identifier.

    Args:
        plan_name: The exact canonical name of the plan as returned by
            `list_all_plan_names_tool`.

    Returns:
        Integer ``plan_id`` for *plan_name*, or ``None`` if the plan does not
        exist.
    """

    return get_plan_id(plan_name)


@_make_tool
def get_plan_aliases_tool(plan_name: str) -> List[str]:
    """List any stored aliases (nick-names) for *plan_name*.

    Args:
        plan_name: Canonical plan name whose aliases should be returned.

    Returns:
        A list of alias strings (may be empty).
    """

    return get_plan_aliases(plan_name)


@_make_tool
def get_share_metric_tool(plan_id: int, metric_type: str, as_of_date: str) -> Optional[int]:
    """Fetch a specific share *metric* value for a plan on a given date.

    Args:
        plan_id: Numeric identifier of the plan (see `get_plan_id_tool`).
        metric_type: Metric to retrieve – e.g. ``"outstanding"`` or
            ``"available"``.
        as_of_date: ISO date string ``YYYY-MM-DD`` (for example ``"2010-12-31"``).

    Returns:
        Integer share count or ``None`` when the filing did not disclose a
        value for that metric/date combination.
    """

    return get_share_metric(plan_id, metric_type, as_of_date)


@_make_tool
def get_latest_share_metric_tool(plan_id: int, metric_type: str) -> Optional[int]:
    """Return the most recent non-null value of a share *metric* for a plan.

    Args:
        plan_id: Numeric identifier of the plan.
        metric_type: Metric of interest (e.g. ``"outstanding"``).

    Returns:
        The latest integer value recorded for *metric_type*, or ``None`` if no
        value exists.
    """

    return get_latest_share_metric(plan_id, metric_type)


@_make_tool
def get_total_shares_tool(metric_type: str, as_of_date: str) -> int:
    """Aggregate a share *metric* across all plans on a specific date.

    Args:
        metric_type: Metric to aggregate (e.g. ``"outstanding"``).
        as_of_date: ISO date string ``YYYY-MM-DD``.

    Returns:
        The sum of *metric_type* shares across every plan for *as_of_date*.
    """

    return get_total_shares(metric_type, as_of_date)


@_make_tool
def get_latest_outstanding_shares_tool(plan_name: str) -> Optional[int]:
    """Convenience wrapper that returns the latest *outstanding* share count.

    Args:
        plan_name: Canonical name of the incentive plan.

    Returns:
        Most recent integer count of outstanding shares, or ``None`` if not
        disclosed.
    """

    return get_latest_outstanding_shares(plan_name)


@_make_tool
def list_phantom_share_plans_tool() -> List[str]:
    """Return names of plans categorised as *phantom* (pure trivia).

    Returns:
        A list of phantom-share programme names.  Irrelevant to the equity
        percentage calculation but provided for completeness.
    """

    return list_phantom_share_plans()


@_make_tool
def get_inception_year_tool(plan_name: str) -> Optional[int]:
    """Return the year *plan_name* was introduced.

    Args:
        plan_name: Canonical name of the plan.

    Returns:
        Four-digit integer year or ``None`` if unknown.
    """

    return get_inception_year(plan_name)


###############################################################################
#                            ──  Tool registry  ──                            #
###############################################################################

TOOLS = [
    list_all_plan_names_tool,
    get_plan_id_tool,
    get_plan_aliases_tool,
    get_share_metric_tool,
    get_latest_share_metric_tool,
    get_total_shares_tool,
    get_latest_outstanding_shares_tool,
    list_phantom_share_plans_tool,
    get_inception_year_tool,
]