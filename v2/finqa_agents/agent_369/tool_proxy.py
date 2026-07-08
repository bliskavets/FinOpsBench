from __future__ import annotations

"""tool_proxy.py
This module exposes the same domain-specific helper functions that live in
`tools_augmented.py`, but it wraps each of them with the `@smolagents.tools.tool`
 decorator so that a `ToolCallingAgent` (see `agent_runner.py`) can invoke them
through the standard *function-calling* interface.

The list `TOOLS` is what `agent_runner.py` imports and provides to the agent.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Source functions (actual business logic) – imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_available_years,
    get_tax_benefit_balance,
    get_beginning_balance,
    get_ending_balance,
    list_tax_benefit_movements,
    compute_net_movement,
    get_tax_expense_components,  # noise / distractor
)

# ---------------------------------------------------------------------------
# Wrap each function with @_make_tool so that *smolagents* can call it.
# NOTE:  The decorator requires that every argument appearing in the function
#        signature is documented in the docstring – otherwise JSON-schema
#        generation fails.  Hence, all tools below use explicit *Args* blocks.
# ---------------------------------------------------------------------------


@_make_tool
def get_available_years_tool() -> List[int]:
    """Return all fiscal years for which any unrecognised-tax-benefit data exist."""

    return get_available_years()


@_make_tool
def get_tax_benefit_balance_tool(year: int, period: str) -> float:
    """Return the unrecognised-tax-benefit balance for a given *year* and *period*.

    Args:
        year: Calendar year (e.g., 2007).
        period: Either ``"beginning"`` or ``"ending"`` (case-insensitive).

    Returns:
        Balance in millions of USD.
    """

    return get_tax_benefit_balance(year, period)


@_make_tool
def get_beginning_balance_tool(year: int) -> float:
    """Beginning (1 January) balance of unrecognised tax benefits for *year*.

    Args:
        year: Calendar year for which to fetch the opening balance (e.g., 2007).

    Returns:
        Balance in millions of USD.
    """

    return get_beginning_balance(year)


@_make_tool
def get_ending_balance_tool(year: int) -> float:
    """Ending (31 December) balance of unrecognised tax benefits for *year*.

    Args:
        year: Calendar year for which to fetch the closing balance (e.g., 2007).

    Returns:
        Balance in millions of USD.
    """

    return get_ending_balance(year)


@_make_tool
def list_tax_benefit_movements_tool(year: int) -> List[Tuple[str, float]]:
    """Return the reconciliation line-items (description, amount) for *year*.

    Args:
        year: Calendar year whose reconciliation items should be listed.

    Returns:
        A list of tuples ``(description, amount_in_millions)``.
    """

    return list_tax_benefit_movements(year)


@_make_tool
def compute_net_movement_tool(year: int) -> float:
    """Sum of reconciliation line-items – i.e., the net change during *year*.

    Args:
        year: Calendar year for which to compute the net change (e.g., 2007).

    Returns:
        Net change in millions of USD.
    """

    return compute_net_movement(year)


# ------------------------- Noise / distraction tool -------------------------


@_make_tool
def get_tax_expense_components_tool(year: int) -> Tuple[float, float]:
    """Return the (current, deferred) income-tax expense for *year*.

    This information is *not* required for answering the main question but is
    provided to add realism and potential distractions.

    Args:
        year: Calendar year for which to retrieve the components.

    Returns:
        A tuple ``(current_expense, deferred_expense)`` – both in millions of
        USD.
    """

    return get_tax_expense_components(year)


# ---------------------------------------------------------------------------
# The list imported by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_available_years_tool,
    get_beginning_balance_tool,
    get_ending_balance_tool,
    get_tax_benefit_balance_tool,
    list_tax_benefit_movements_tool,
    compute_net_movement_tool,
    get_tax_expense_components_tool,  # included to mirror tools_augmented.py
]
