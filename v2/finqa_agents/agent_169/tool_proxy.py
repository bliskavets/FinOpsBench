from __future__ import annotations

"""tool_proxy.py

Expose the augmented-finance helpers as *smolagents* tools.

smolagents validates a tool’s signature by inspecting its docstring; every
parameter must be documented under an ``Args`` section.  The wrappers below
therefore follow the same style used in the positive example so that the
JSON-schema generation succeeds.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helpers from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plans,
    get_plan_id_by_name,
    list_metric_types,
    get_metric_id_by_name,
    list_years_for_plan_metric,
    fetch_metric_amount,
    fetch_contribution_expense,
    fetch_total_assets,
    fetch_participant_count,
    compute_percentage_change,
)

###############################################################################
# 1️⃣  Wrap each helper                                                       #
###############################################################################


@_make_tool
def list_plans_tool() -> List[str]:
    """Return the names of all benefit plans stored in the finance database.

    Args:
        None
    Returns:
        List[str]: Plan names ordered by their internal ID.
    """

    return list_plans()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> int:
    """Translate a human-readable plan name to its numeric internal ID.

    Args:
        plan_name (str): Case-insensitive name such as
            ``"401(k) Salary Deferral Program"``.
    Returns:
        int: Primary-key identifier of the plan.
    """

    return get_plan_id_by_name(plan_name)


@_make_tool
def list_metric_types_tool() -> List[Tuple[str, str]]:
    """Enumerate every metric type together with its storage unit.

    Args:
        None
    Returns:
        List[Tuple[str, str]]: Tuples of ``(metric_name, unit)``.
    """

    return list_metric_types()


@_make_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Resolve a metric name to its numeric ID.

    Args:
        metric_name (str): Example – ``"contribution_expense"``.
    Returns:
        int: Metric identifier used inside the database.
    """

    return get_metric_id_by_name(metric_name)


@_make_tool
def list_years_for_plan_metric_tool(plan_id: int, metric_id: int) -> List[int]:
    """List fiscal years that have data for a specific (plan, metric) pair.

    Args:
        plan_id (int): Internal plan identifier as returned by
            ``get_plan_id_by_name_tool``.
        metric_id (int): Internal metric identifier as returned by
            ``get_metric_id_by_name_tool``.
    Returns:
        List[int]: Sorted fiscal years, e.g. ``[2004, 2005, 2006]``.
    """

    return list_years_for_plan_metric(plan_id, metric_id)


@_make_tool
def fetch_metric_amount_tool(plan_id: int, metric_id: int, year: int) -> float:
    """Fetch the numeric amount stored for the given plan/metric/year.

    Args:
        plan_id (int): Internal plan identifier.
        metric_id (int): Internal metric identifier.
        year (int): Fiscal year (e.g. 2006).
    Returns:
        float: Amount expressed in the unit tied to *metric_id* (for
        ``contribution_expense`` this is *millions of USD*).
    """

    return fetch_metric_amount(plan_id, metric_id, year)


@_make_tool
def fetch_contribution_expense_tool(plan_name: str, year: int) -> float:
    """Convenience wrapper that returns contribution expense (millions USD).

    Args:
        plan_name (str): Human-readable plan name.
        year (int): Fiscal year of interest.
    Returns:
        float: Contribution expense in millions of USD.
    """

    return fetch_contribution_expense(plan_name, year)


# ---------------------------------------------------------------------------
# Supplementary / distractor helpers – included for completeness
# ---------------------------------------------------------------------------

@_make_tool
def fetch_total_assets_tool(plan_name: str, year: int) -> Optional[float]:
    """Return total assets for *plan_name* in *year*.

    Args:
        plan_name (str): Human-readable plan name.
        year (int): Fiscal year.
    Returns:
        Optional[float]: Total assets (millions USD) or ``None`` if absent.
    """

    return fetch_total_assets(plan_name, year)


@_make_tool
def fetch_participant_count_tool(plan_name: str, year: int) -> Optional[int]:
    """Return participant count for *plan_name* in *year*.

    Args:
        plan_name (str): Human-readable plan name.
        year (int): Fiscal year.
    Returns:
        Optional[int]: Number of participants or ``None`` if absent.
    """

    return fetch_participant_count(plan_name, year)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, precision: int = 0) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): The later / comparison value.
        old_value (float): The baseline value.
        precision (int, optional): Decimal digits in the formatted output.
            Defaults to ``0`` (nearest integer).
    Returns:
        str: Formatted percentage string such as ``"10%"``.
    """

    return compute_percentage_change(new_value, old_value, precision=precision)

###############################################################################
# 2️⃣  Export the list of tool callables expected by agent_runner.py
###############################################################################

TOOLS = [
    list_plans_tool,
    get_plan_id_by_name_tool,
    list_metric_types_tool,
    get_metric_id_by_name_tool,
    list_years_for_plan_metric_tool,
    fetch_metric_amount_tool,
    fetch_contribution_expense_tool,
    fetch_total_assets_tool,       # optional / distractor
    fetch_participant_count_tool,  # optional / distractor
    compute_percentage_change_tool,
]
