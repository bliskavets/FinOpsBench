from __future__ import annotations

"""Proxy layer that exposes the domain-specific helpers from
`tools_augmented.py` as *smolagents*-compatible callable tools.

Only the four functions that are actually relevant to solving the task are
wrapped and surfaced through the `TOOLS` list expected by `agent_runner.py`.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_beginning_valuation_allowance_balance,
    get_valuation_allowance_movements,
    get_total_valuation_allowance_movements,
    craft_change_phrase,
)

###############################################################################
# Tool wrappers – each helper is decorated with @_make_tool so that the LLM
# agent can discover and invoke it dynamically.
###############################################################################


@_make_tool
def get_beginning_valuation_allowance_balance_tool(year: int) -> int:
    """Return the opening valuation-allowance balance for *year*.

    Args:
        year: Four-digit fiscal year (e.g., 2013).

    Returns:
        Signed integer (thousands of USD) representing the beginning balance.
    """

    return get_beginning_valuation_allowance_balance(year)


@_make_tool
def get_valuation_allowance_movements_tool(year: int) -> List[Tuple[str, int]]:
    """Return all intra-year valuation-allowance movements for *year*.

    Args:
        year: Fiscal year, e.g. 2014.

    Returns:
        A list of ``(movement_type, amount_thousands)`` tuples.
    """

    return get_valuation_allowance_movements(year)


@_make_tool
def get_total_valuation_allowance_movements_tool(year: int) -> int:
    """Return the aggregate of all valuation-allowance movements for *year*.

    Args:
        year: Four-digit fiscal year (e.g., 2015).

    Returns:
        Signed integer (thousands of USD) equal to the sum of all movements.
    """

    return get_total_valuation_allowance_movements(year)


@_make_tool
def craft_change_phrase_tool(delta: int) -> str:
    """Convert *delta* into the human-readable phrase required by the task.

    Args:
        delta: Signed integer (thousands of USD); positive ⇒ increase, negative
               ⇒ decrease.

    Returns:
        Phrase like "increased $ 24,641 thousand".
    """

    return craft_change_phrase(delta)


###############################################################################
# List of tools to be imported by `agent_runner.py`
###############################################################################

TOOLS = [
    get_beginning_valuation_allowance_balance_tool,
    get_valuation_allowance_movements_tool,
    get_total_valuation_allowance_movements_tool,
    craft_change_phrase_tool,
]
