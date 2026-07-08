from __future__ import annotations

"""tool_proxy.py – thin wrappers that expose the helper functions defined in
`tools_augmented.py` to *smolagents* via its `@tool` decorator.

The list `TOOLS` is imported by `agent_runner.py`, therefore we must export the
wrapped callables in that exact iterable.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# Domain helpers (pure functions that hit the synthetic SQLite DB or do maths)
from tools_augmented import (
    list_period_labels,
    list_components,
    list_component_balances_for_period,
    get_component_balance,
    compute_percentage_change,
    compute_absolute_change,
)

###############################################################################
# Wrapper functions – one per public helper
###############################################################################


@_make_tool
def list_period_labels_tool() -> List[str]:
    """Return every human-readable *period label* stored in the DB.

    Returns:
        List[str]: Examples include "balance at September 30 2011".
    """

    return list_period_labels()


@_make_tool
def list_components_tool() -> List[str]:
    """Return the component names used in the unrecognised-tax-benefit table.

    Returns:
        List[str]: For example ["Gross", "State portion", "Foreign portion", ...].
    """

    return list_components()


@_make_tool
def list_component_balances_for_period_tool(period_label: str) -> List[Dict[str, int]]:  # noqa: E501
    """Return balances for *all* components within the given period.

    Args:
        period_label (str): Label such as "balance at September 30 2011".

    Returns:
        List[Dict[str, int]]: Each dict has keys ``component`` (str) and
        ``amount`` (int, thousands USD).
    """

    return list_component_balances_for_period(period_label)


@_make_tool
def get_component_balance_tool(period_label: str, component_name: str) -> int:
    """Return the balance amount (thousands USD) for a single component/period.

    Args:
        period_label (str): Human-readable period label.
        component_name (str): Component name (case-insensitive).

    Returns:
        int: Balance in thousands of U.S. dollars.
    """

    return get_component_balance(period_label, component_name)


@_make_tool
def compute_percentage_change_tool(old_amount: int, new_amount: int, rounding: str = "nearest") -> str:  # noqa: E501
    """Compute the percentage change from *old_amount* → *new_amount*.

    Args:
        old_amount (int): Base value (thousands USD).
        new_amount (int): New value (thousands USD).
        rounding (str, optional): "nearest" (default), "floor", or "ceiling".

    Returns:
        str: Percentage change rendered like "63%".
    """

    return compute_percentage_change(old_amount, new_amount, rounding)


@_make_tool
def compute_absolute_change_tool(old_amount: int, new_amount: int) -> int:
    """Return *new_amount − old_amount* in the same units provided.

    Args:
        old_amount (int): Original amount (thousands USD).
        new_amount (int): New amount (thousands USD).

    Returns:
        int: Absolute change (thousands USD).
    """

    return compute_absolute_change(old_amount, new_amount)


###############################################################################
# Public export – the agent runner will import this list verbatim.
###############################################################################

TOOLS = [
    list_period_labels_tool,
    list_components_tool,
    list_component_balances_for_period_tool,
    get_component_balance_tool,
    compute_percentage_change_tool,
    compute_absolute_change_tool,
]
