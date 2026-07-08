"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Wrap the low-level helper functions defined in *tools_augmented.py* with the
`@tool` decorator shipped with Hugging-Face’s *smolagents* package so that they
can be executed by a `ToolCallingAgent`.  The wrapped callables are exposed via
THE exported list variable `TOOLS`, which is imported by *agent_runner.py*.
"""
from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually do the work
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_total_net_cash_financing,
    list_category_names,
    get_transactions_for_category,
    sum_amounts,
    absolute_value,
    get_fiscal_year_commentary,
)

# ---------------------------------------------------------------------------
# Wrap every helper with @tool so smolagents can call them
# ---------------------------------------------------------------------------


@_make_tool
def get_total_net_cash_financing_tool(year: int) -> float:
    """Return the **signed** net cash provided (+) or used (–) by financing activities.

    Args:
        year: Fiscal year for which to fetch the net-cash figure (e.g. ``2018``).

    Returns:
        The signed amount in **millions of U.S. dollars**.  Negative values mean
        a net cash outflow, positive values mean a net cash inflow.
    """
    return get_total_net_cash_financing(year)


@_make_tool
def list_category_names_tool() -> List[str]:
    """Return a list of every financing cash-flow category in the database.

    Returns:
        A list such as ``["cash_dividends", "share_repurchases", …]`` sorted
        alphabetically.
    """
    return list_category_names()


@_make_tool
def get_transactions_for_category_tool(year: int, category_name: str) -> List[float]:
    """Return all transaction amounts for *category_name* in *year*.

    Args:
        year:  Fiscal year of interest (for example ``2018``).
        category_name: Financing category whose transactions you need – e.g.
            ``"share_repurchases"``.

    Returns:
        A list of **signed** amounts (millions of USD).  Negative numbers are
        cash outflows, positive numbers are inflows.
    """
    return get_transactions_for_category(year, category_name)


@_make_tool
def sum_amounts_tool(numbers: List[float]) -> float:
    """Sum a list of numeric values.

    Args:
        numbers: List of ``int`` or ``float`` values to add up.

    Returns:
        The arithmetic sum as a ``float``.
    """
    return sum_amounts(numbers)


@_make_tool
def absolute_value_tool(number: float) -> float:
    """Return the non-negative magnitude of *number*.

    Args:
        number: Any numeric value (positive or negative).

    Returns:
        Absolute value as a ``float``.
    """
    return absolute_value(number)


@_make_tool
def get_fiscal_year_commentary_tool(year: int) -> str:
    """Return the management commentary stored for *year*.

    Args:
        year: Fiscal year whose narrative commentary you want.

    Returns:
        A plain-text string of commentary.  (This tool is **not necessary** to
        answer the target question; it exists mainly as a distractor.)
    """
    return get_fiscal_year_commentary(year)


# ---------------------------------------------------------------------------
# Public list imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    get_total_net_cash_financing_tool,
    list_category_names_tool,
    get_transactions_for_category_tool,
    sum_amounts_tool,
    absolute_value_tool,
    get_fiscal_year_commentary_tool,
]
