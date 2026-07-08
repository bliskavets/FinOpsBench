from __future__ import annotations

"""tool_proxy.py

This module exposes the **exact** same high-level functions that exist in
``tools_augmented.py`` but wrapped with the ``@tool`` decorator from
*smolagents*.  The ``agent_runner.py`` script merely imports the ``TOOLS``
list defined here, so we only need to make sure every useful function is
present in that list.
"""

from typing import List, Dict, Any, Union
from datetime import date

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* Python callables (NOT decorated) from the augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_equity_compensation_plans,
    get_plan_requires_additional_approval,
    list_award_types_for_plan,
    get_award_quantity,
    get_remaining_shares_available,
    get_stock_price_on_date,  # noise tool
    get_approval_history,     # noise tool
)

###############################################################################
# Wrap each function with @tool so the LLM can invoke them                    #
###############################################################################

@_make_tool
def list_equity_compensation_plans_tool() -> List[str]:
    """Return the names of all equity-compensation plans maintained by the company."""
    return list_equity_compensation_plans()


@_make_tool
def get_plan_requires_additional_approval_tool(plan_name: str) -> bool:
    """Tell whether *plan_name* needs extra shareholder approvals for future issuances.

    Args:
        plan_name: Human-readable name of an equity-compensation plan.

    Returns:
        True  – the plan *does* need additional approvals.
        False – the plan can keep issuing shares without further approvals.
    """
    return get_plan_requires_additional_approval(plan_name)


@_make_tool
def list_award_types_for_plan_tool(plan_name: str) -> List[str]:
    """List the distinct award types (share, unit, option, …) ever granted under *plan_name*.

    Args:
        plan_name: Name of the equity-compensation plan.

    Returns:
        A list of award-type strings, e.g. ["share", "unit", "option"].
    """
    return list_award_types_for_plan(plan_name)


@_make_tool
def get_award_quantity_tool(plan_name: str, fiscal_year: int, award_type: str) -> int:
    """Return how many awards of *award_type* were granted under *plan_name* in *fiscal_year*.

    Args:
        plan_name: Equity-compensation plan name.
        fiscal_year: Fiscal year (e.g. 2018).
        award_type: Award category such as "share" or "unit".

    Returns:
        Integer quantity of awards granted; 0 if none.
    """
    return get_award_quantity(plan_name, fiscal_year, award_type)


@_make_tool
def get_remaining_shares_available_tool(plan_name: str, as_of_date: Union[str, date]) -> int:
    """Return shares still available for issuance under *plan_name* on *as_of_date*.

    Args:
        plan_name: Name of the equity-compensation plan.
        as_of_date: ISO-8601 date ("YYYY-MM-DD") or datetime.date instance.

    Returns:
        Number of shares that may yet be issued under the plan on that date.
    """
    return get_remaining_shares_available(plan_name, as_of_date)


# ---------------------------------------------------------------------------
# Supplementary / noise tools (not necessary for the optimal answer)         #
# ---------------------------------------------------------------------------

@_make_tool
def get_stock_price_on_date_tool(trade_date: Union[str, date]) -> float:
    """Return the company’s closing stock price on *trade_date* (noise tool).

    Args:
        trade_date: ISO date string ("YYYY-MM-DD") or datetime.date.

    Returns:
        Closing price in USD.
    """
    return get_stock_price_on_date(trade_date)


@_make_tool
def get_approval_history_tool(plan_name: str) -> List[Dict[str, Any]]:
    """Return past shareholder approvals for *plan_name* (noise tool).

    Args:
        plan_name: Equity-compensation plan.

    Returns:
        List of dicts with keys ``approval_date`` and ``shares_approved``.
    """
    return get_approval_history(plan_name)


###############################################################################
# Public constant: the list imported by agent_runner.py                       #
###############################################################################

TOOLS = [
    list_equity_compensation_plans_tool,
    get_plan_requires_additional_approval_tool,
    list_award_types_for_plan_tool,
    get_award_quantity_tool,
    get_remaining_shares_available_tool,
    # --- supplementary tools ------------------------------------------------
    get_stock_price_on_date_tool,
    get_approval_history_tool,
]
