from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------
Expose *smolagents*-compatible tool wrappers around the low-level helpers
implemented in ``tools_augmented.py``.

The file is imported by ``agent_runner.py`` which expects a module-level
variable called **TOOLS** containing a list of tool objects created with
``@smolagents.tools.tool``.  These tools let an LLM agent retrieve the
relevant data from the synthetic SQLite database and perform basic maths
operations when answering the question:
    "What is the percent change of benefits expected to be paid between
    2017 and 2018?"
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_plans_included_in_total,
    get_expected_payment_for_plan,
    get_total_expected_benefit_payment,
    calculate_percent_change,
    get_stock_repurchase_cost,
    get_employee_match_contribution,
)

###############################################################################
# Core tools (required for the optimal reasoning path)
###############################################################################


@_make_tool
def list_plans_included_in_total_tool() -> List[str]:  # noqa: D401
    """Return the names of benefit plans included in the headline total.

    Returns:
        A list of plan names sorted alphabetically.
    """
    return list_plans_included_in_total()


@_make_tool
def get_expected_payment_for_plan_tool(year: int, plan_name: str) -> Optional[float]:
    """Retrieve the expected payment for *plan_name* in *year*.

    Args:
        year: Four-digit calendar year (e.g. ``2017``).
        plan_name: Exact plan name as returned by
            :pyfunc:`list_plans_included_in_total_tool`.

    Returns:
        The expected payment in **millions** of USD or ``None`` if missing.
    """
    return get_expected_payment_for_plan(year, plan_name)


@_make_tool
def get_total_expected_benefit_payment_tool(year: int) -> Optional[float]:
    """Return the total expected benefit payment for *year*.

    Args:
        year: Four-digit calendar year (e.g. ``2018``).

    Returns:
        Company-wide total (millions of USD) or ``None`` when unavailable.
    """
    return get_total_expected_benefit_payment(year)


@_make_tool
def calculate_percent_change_tool(start_value: float, end_value: float) -> float:
    """Compute the absolute percent change from *start_value* to *end_value*.

    Args:
        start_value: Baseline numeric value (must not be zero).
        end_value: Comparison numeric value.

    Returns:
        Absolute percent change (e.g. ``11.11`` for an 11.11 % change).
    """
    return calculate_percent_change(start_value, end_value)

###############################################################################
# Distraction / noise tools – not needed for the correct solution but included
# so that the agent_runner can expose the full original action space.
###############################################################################


@_make_tool
def get_stock_repurchase_cost_tool(year: int) -> Optional[float]:
    """Return the amount spent on stock repurchases for *year*.

    Args:
        year: Fiscal year (e.g. ``2016``).

    Returns:
        Amount in millions of USD, or ``None`` if not recorded.
    """
    return get_stock_repurchase_cost(year)


@_make_tool
def get_employee_match_contribution_tool(year: int, country: str) -> Optional[float]:
    """Return the company match contribution for *year*/*country*.

    Args:
        year: Fiscal year (e.g. ``2016``).
        country: ISO country code such as ``"US"`` or ``"PR"``.

    Returns:
        Contribution amount in millions of USD, or ``None`` if unavailable.
    """
    return get_employee_match_contribution(year, country)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_plans_included_in_total_tool,
    get_expected_payment_for_plan_tool,
    get_total_expected_benefit_payment_tool,
    calculate_percent_change_tool,
    # -- decoys --
    get_stock_repurchase_cost_tool,
    get_employee_match_contribution_tool,
]
