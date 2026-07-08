from __future__ import annotations
"""tool_proxy.py
---------------------------------------------------------------------
This module exposes the tool functions defined in *tools_augmented.py*
so they can be consumed by HuggingFace's *smolagents* framework.  Each
wrapper is decorated with `@smolagents.tools.tool`, which turns the
Python callable into a JSON-schema aware tool object that the agent can
invoke.  The list `TOOLS` is what `agent_runner.py` imports when it
constructs a `ToolCallingAgent` instance.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_fiscal_years,
    get_repurchase_reserve_balance,
    get_repurchase_reserve_components,
    get_warranty_reserve_balance_end,
    compute_difference,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return a chronologically ordered list of fiscal years.

    Returns:
        List[int]: A list such as ``[2006, 2007, 2008, ...]`` representing all
        fiscal years present in the synthetic database.
    """

    return list_fiscal_years()


@_make_tool
def get_repurchase_reserve_balance_tool(year: int, balance_type: str = "end") -> int:  # noqa: D401, E501
    """Fetch the repurchase-reserve balance for the specified year.

    Args:
        year (int): Fiscal year for which to retrieve the balance (e.g. ``2009``).
        balance_type (str, optional): Either ``"begin"`` or ``"end"``. Defaults
            to ``"end"``.

    Returns:
        int: The reserve balance expressed in **millions** of U.S. dollars.
    """

    return get_repurchase_reserve_balance(year, balance_type=balance_type)


@_make_tool
def get_repurchase_reserve_components_tool(year: int) -> List[Tuple[str, int]]:  # noqa: E501
    """Return the reconciliation components of the reserve for a given year.

    Args:
        year (int): Fiscal year of interest.

    Returns:
        List[Tuple[str, int]]: A list of ``(component_type, amount)`` tuples
        where *amount* is in millions of dollars.
    """

    return get_repurchase_reserve_components(year)


@_make_tool
def get_warranty_reserve_balance_end_tool(year: int) -> int:
    """Return the year-end *warranty* reserve balance (distractor).

    Args:
        year (int): Fiscal year for which to fetch the balance.

    Returns:
        int: Warranty-reserve balance at year-end, in millions of dollars.
    """

    return get_warranty_reserve_balance_end(year)


@_make_tool
def compute_difference_tool(value_later: int, value_earlier: int) -> int:
    """Compute an arithmetic difference.

    Args:
        value_later (int): The later (minuend) value.
        value_earlier (int): The earlier (subtrahend) value.

    Returns:
        int: ``value_later - value_earlier``.
    """

    return compute_difference(value_later, value_earlier)

###############################################################################
#                          REGISTRY CONSUMED BY RUNNER                        #
###############################################################################

TOOLS = [
    list_fiscal_years_tool,
    get_repurchase_reserve_balance_tool,
    get_repurchase_reserve_components_tool,
    get_warranty_reserve_balance_end_tool,
    compute_difference_tool,
]