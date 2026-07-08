from __future__ import annotations

"""Proxy module that exposes the domain-specific toolbox in the format
expected by *smolagents*.

The *agent_runner.py* script imports ``TOOLS`` from this file and feeds the
contained objects directly to ``ToolCallingAgent``.  Therefore every element
in the list must already be decorated with ``@smolagents.tools.tool`` so that
it is an instance of ``smolagents.Tool`` (and not a plain Python callable).
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator that converts a function into a Tool object

# ---------------------------------------------------------------------------
#  Domain-level logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    list_years_with_receivable_data,
    get_receivable_balance,
    list_years_with_payable_data,
    get_payable_balance,
)

###############################################################################
#                            TOOL WRAPPERS                                    #
###############################################################################

@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return the names of **all** money-pool categories stored in the DB.

    Returns:
        List[str]: e.g. ``["Receivables", "Payables", ...]``.
    """

    return list_available_categories()


@_make_tool
def list_years_with_receivable_data_tool(start_year: int, end_year: int) -> List[int]:
    """List fiscal years inside *[start_year, end_year]* that contain
    *Receivables* balances.

    Args:
        start_year (int): First year of the inclusive interval.
        end_year   (int): Last year of the inclusive interval.

    Returns:
        List[int]: Chronologically sorted years that have data.
    """

    return list_years_with_receivable_data(start_year, end_year)


@_make_tool
def get_receivable_balance_tool(year: int) -> int:
    """Fetch the money-pool *Receivables* balance for a given fiscal year.

    Args:
        year (int): Fiscal year of interest (e.g., 2014).

    Returns:
        int: Balance expressed in **thousands of dollars**.
    """

    return get_receivable_balance(year)


# ---------------------------  Distraction tools  ---------------------------

@_make_tool
def list_years_with_payable_data_tool(start_year: int, end_year: int) -> List[int]:
    """Years with *Payables* data – mostly irrelevant to the main task.

    Args:
        start_year (int): First year.
        end_year   (int): Last year.

    Returns:
        List[int]: Years containing *Payables* balances.
    """

    return list_years_with_payable_data(start_year, end_year)


@_make_tool
def get_payable_balance_tool(year: int) -> int:
    """Return the *Payables* balance (in thousands) for *year*.

    Args:
        year (int): Fiscal year (e.g., 2015).

    Returns:
        int: Payables balance expressed in thousands of dollars.
    """

    return get_payable_balance(year)


###############################################################################
#                     List of tool objects exposed to the agent               #
###############################################################################

TOOLS = [
    list_available_categories_tool,
    list_years_with_receivable_data_tool,
    get_receivable_balance_tool,
    list_years_with_payable_data_tool,
    get_payable_balance_tool,
]
