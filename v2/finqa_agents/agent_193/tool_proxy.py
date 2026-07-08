"""tool_proxy.py – Thin *smolagents* wrappers around the augmented finance toolset.

This module exposes the exact same business-logic functions found in
`tools_augmented.py` but decorated with `@_make_tool` so that they can be
consumed by HuggingFace’s *smolagents* `ToolCallingAgent`.

The public contract expected by `agent_runner.py` is a single variable named
`TOOLS` holding a list of the decorated callables.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_available_years,
    get_capital_plan_id,
    list_budget_categories,
    get_category_id_by_name,
    get_allocations_for_plan,
    get_allocation_amount,
    convert_to_millions,
    get_audit_trail_for_allocation,
)

###############################################################################
# 1.  Decorated wrappers – the @tool decorator inspects the docstring to build
#     an OpenAI-function schema automatically.  Each parameter **must** be
#     documented explicitly for smolagents to work safely.
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which a capital plan exists.

    Returns:
        List[int]: Sorted list of years present in the ``capital_plans`` table.
    """
    return list_available_years()


@_make_tool
def get_capital_plan_id_tool(year: int) -> int:
    """Fetch the internal identifier of the capital plan for a given *year*.

    Args:
        year (int): Fiscal year of interest (e.g., ``2015``).

    Returns:
        int: Primary-key value (``plan_id``) in the ``capital_plans`` table.
    """
    return get_capital_plan_id(year)


@_make_tool
def list_budget_categories_tool() -> List[str]:
    """List every budget-category name available in the catalogue.

    Returns:
        List[str]: Alphabetically sorted list of names such as ``"total"``,
        ``"ptc"``, …
    """
    return list_budget_categories()


@_make_tool
def get_category_id_by_name_tool(name: str) -> int:
    """Translate a *category name* (e.g. ``"ptc"``) to its numeric id.

    Args:
        name (str): Case-insensitive budget-category label.

    Returns:
        int: Primary-key value in the ``budget_categories`` table.
    """
    return get_category_id_by_name(name)


@_make_tool
def get_allocations_for_plan_tool(plan_id: int) -> List[Dict[str, Any]]:
    """Return **all** allocation rows linked to the specified capital plan.

    Args:
        plan_id (int): Identifier obtained from :pyfunc:`get_capital_plan_id`.

    Returns:
        List[Dict[str, Any]]: Each dict has ``category_id``, ``amount`` and
        ``unit`` (``"billion"`` or ``"million"``).
    """
    return get_allocations_for_plan(plan_id)


@_make_tool
def get_allocation_amount_tool(plan_id: int, category_id: int) -> Tuple[float, str]:
    """Return the amount and unit for the `(plan_id, category_id)` allocation.

    Args:
        plan_id (int): Capital-plan identifier.
        category_id (int): Budget-category identifier.

    Returns:
        Tuple[float, str]: ``(amount, unit)`` where *unit* is either
        ``"billion"`` or ``"million"``.
    """
    return get_allocation_amount(plan_id, category_id)


@_make_tool
def convert_to_millions_tool(amount: float, unit: str) -> float:
    """Convert a monetary value to *millions* of USD.

    Args:
        amount (float): Numeric magnitude captured in the DB.
        unit (str): Unit label – must be ``"billion"`` or ``"million"``.

    Returns:
        float: Value expressed in **millions** of dollars.
    """
    return convert_to_millions(amount, unit)


@_make_tool
def get_audit_trail_for_allocation_tool(allocation_id: int) -> List[Dict[str, Any]]:
    """Return the historical audit-trail for a given allocation (**decoy**).

    Args:
        allocation_id (int): Primary-key of the allocation row.

    Returns:
        List[Dict[str, Any]]: Chronological list of change events. Not required
        to solve the target question; included for realism.
    """
    return get_audit_trail_for_allocation(allocation_id)


###############################################################################
# 2.  Aggregate into the TOOLS list expected by `agent_runner.py`.
###############################################################################

TOOLS = [
    list_available_years_tool,
    get_capital_plan_id_tool,
    list_budget_categories_tool,
    get_category_id_by_name_tool,
    get_allocations_for_plan_tool,
    get_allocation_amount_tool,
    convert_to_millions_tool,
    get_audit_trail_for_allocation_tool,  # optional / distractor
]
