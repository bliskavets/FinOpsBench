from __future__ import annotations

"""tool_proxy.py
This file exposes the domain-specific functions defined in *tools_augmented.py*
as *smolagents*-compatible tools.  The list `TOOLS` is imported by
`agent_runner.py` and handed to the `ToolCallingAgent`.
"""

from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# Low-level business-logic functions (already implemented elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_plans,
    find_plan_id,
    list_fiscal_years_for_plan,
    get_component_expenses,
    get_total_plan_expense,
    compute_percentage_change,
    # Distractors – they are *not* needed to solve the main task but we expose
    # them so the agent sees the same universe of tools as in the original
    # environment.
    list_components,
    get_market_metric_range,
)

# ---------------------------------------------------------------------------
# smolagents helper for turning plain functions into callable *Tool* objects
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Primary tools (likely useful)
###############################################################################

@_make_tool
def list_available_plans_tool() -> List[str]:
    """Return the names of all compensation / bonus plans stored in the DB."""

    return list_available_plans()


@_make_tool
def find_plan_id_tool(plan_name_substring: str) -> Optional[int]:
    """Locate the first plan whose name contains *plan_name_substring* (case-insensitive).

    Args:
        plan_name_substring: Keyword(s) to search for inside the plan name.

    Returns:
        The numeric *plan_id* of the first match, or ``None`` if not found.
    """

    return find_plan_id(plan_name_substring)


@_make_tool
def list_fiscal_years_for_plan_tool(plan_id: int) -> List[int]:
    """List fiscal years with expense rows for the specified plan.

    Args:
        plan_id: Identifier returned by :pyfunc:`find_plan_id_tool`.

    Returns:
        Sorted list of years such as ``[2015, 2016, 2017]``.
    """

    return list_fiscal_years_for_plan(plan_id)


@_make_tool
def get_component_expenses_tool(plan_id: int, fiscal_year: int) -> List[Tuple[str, float]]:
    """Return a component-level breakdown of expenses (in millions).

    Args:
        plan_id: Numeric plan identifier.
        fiscal_year: Four-digit fiscal year (e.g., 2016).

    Returns:
        List of tuples ``(component_name, amount_millions)``.
    """

    return get_component_expenses(plan_id, fiscal_year)


@_make_tool
def get_total_plan_expense_tool(plan_id: int, fiscal_year: int) -> float:
    """Return the *total* expense (in millions of USD) for the plan/year.

    Args:
        plan_id: Numeric plan identifier.
        fiscal_year: Year of interest.

    Returns:
        Total expense amount in millions.
    """

    return get_total_plan_expense(plan_id, fiscal_year)


@_make_tool
def compute_percentage_change_tool(start_amount: float, end_amount: float, decimals: int = 2) -> str:
    """Compute the percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount: Baseline value.
        end_amount: New value.
        decimals: Precision of the formatted percentage string.

    Returns:
        String such as ``"76.81%"``.
    """

    return compute_percentage_change(start_amount, end_amount, decimals)

###############################################################################
# Supplementary / distraction tools – not essential for answering but included
###############################################################################

@_make_tool
def list_components_tool() -> List[str]:
    """Return all component names present in the database (distractor)."""

    return list_components()


@_make_tool
def get_market_metric_range_tool(fiscal_year: int, metric: str) -> Optional[Tuple[float, float]]:
    """Return (min, max) values for a market metric (purely ancillary).

    Args:
        fiscal_year: Four-digit fiscal year.
        metric: Metric name (e.g., ``"volatility"``).

    Returns:
        Tuple ``(min_value, max_value)`` or ``None`` if absent.
    """

    return get_market_metric_range(fiscal_year, metric)

# ---------------------------------------------------------------------------
# Public list of tool objects imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_plans_tool,
    find_plan_id_tool,
    list_fiscal_years_for_plan_tool,
    get_component_expenses_tool,
    get_total_plan_expense_tool,
    compute_percentage_change_tool,
    # Distractors
    list_components_tool,
    get_market_metric_range_tool,
]
