from __future__ import annotations

"""tool_proxy.py
Expose the augmented finance-domain functions to *smolagents* by decorating
thin wrappers with ``@_make_tool``.  The decorated callables are gathered in
``TOOLS`` so that ``agent_runner.py`` can import and pass them to the
ToolCallingAgent.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic coming from the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_component_amount,
    compute_difference,
    get_all_components,
    get_interest_expense,       # distractor
    get_total_tax_adjustments,  # distractor
)

# ---------------------------------------------------------------------------
# Tool wrappers – the only purpose is to add the metadata that *smolagents*
# needs.  Implementation simply delegates to the imported functions.
# ---------------------------------------------------------------------------


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return a sorted list of fiscal years that have any tax-benefit data.

    Returns:
        A sorted list of fiscal years present in the database.
    """
    return list_fiscal_years()


@_make_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Fetch a single reconciliation component (in millions of USD).

    Args:
        year: Fiscal year of interest (for example ``2007``).
        component: The component name (for example ``"ending_balance"``).

    Returns:
        The amount, in millions of USD, associated with the requested component.
    """
    return get_component_amount(year, component)


@_make_tool
def compute_difference_tool(start_balance: float, end_balance: float) -> float:
    """Compute ``end_balance − start_balance`` (expressed in millions).

    Args:
        start_balance: Beginning balance.
        end_balance: Ending balance.

    Returns:
        Net change (positive means increase, negative means decrease).
    """
    return compute_difference(start_balance, end_balance)


@_make_tool
def get_all_components_tool(year: int) -> Dict[str, float]:
    """Return a mapping of *all* reconciliation components for a given year.

    Args:
        year: Fiscal year to inspect.

    Returns:
        A mapping from component name to amount (in millions of USD).
    """
    return get_all_components(year)


# ------------------------------ Distractor tools ---------------------------


@_make_tool
def get_interest_expense_tool(year: int) -> float:
    """Return the interest expense related to unrecognized tax benefits.

    Args:
        year: Fiscal year.

    Returns:
        Interest expense expressed in millions of USD.
    """
    return get_interest_expense(year)


@_make_tool
def get_total_tax_adjustments_tool(year: int) -> float:
    """Return the sum of miscellaneous tax adjustments for the year.

    Args:
        year: Fiscal year.

    Returns:
        Total miscellaneous tax adjustments in millions of USD.
    """
    return get_total_tax_adjustments(year)


# ---------------------------------------------------------------------------
# Aggregate the callables into the list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_fiscal_years_tool,
    get_component_amount_tool,
    compute_difference_tool,
    get_all_components_tool,
    get_interest_expense_tool,      # distractor
    get_total_tax_adjustments_tool, # distractor
]

__all__ = ["TOOLS"]