from __future__ import annotations

"""Tool proxy exposing the augmented-finance helpers via *smolagents*.

This module defines light-weight wrappers around the low-level helper
functions found in `tools_augmented.py`.  Each wrapper is decorated with
`@_make_tool` so that *smolagents* can auto-generate JSON-schema specs and
invoke the tools at run-time.

Only this file is imported by `agent_runner.py`; therefore we re-export the
exact set of tools the evaluation harness expects in the global `TOOLS`
variable.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    fetch_commitment_breakdown,
    fetch_commitment_summary,
    list_commitment_years,
    list_operating_expense_years,
    fetch_operating_expense,
)

###############################################################################
# Core tools – required to solve the task                                    #
###############################################################################


@_make_tool
def list_commitment_years_tool() -> List[str]:
    """Return all fiscal years that have commitment *component* data.

    Returns:
        A list of year strings such as ``["2016", "2017", ...]``.
    """

    return list_commitment_years()


@_make_tool
def fetch_commitment_breakdown_tool(year: str) -> List[Tuple[str, float]]:  # noqa: D401
    """Retrieve component-level purchase commitments for *year*.

    Args:
        year: Fiscal year of interest (e.g. ``"2016"``).

    Returns:
        A list of ``(component_name, amount_in_millions)`` tuples.
    """

    return fetch_commitment_breakdown(year)


@_make_tool
def fetch_commitment_summary_tool(category: str) -> float:
    """Return an already-aggregated purchase-commitment amount.

    Args:
        category: High-level summary bucket such as ``"total"`` or
            ``"thereafter"``.

    Returns:
        Amount in millions of USD for the requested *category*.
    """

    return fetch_commitment_summary(category)

###############################################################################
# Supplementary / distractor tools – not needed for the optimal solution      #
###############################################################################


@_make_tool
def list_operating_expense_years_tool() -> List[int]:
    """List years that have operating-expense data (decoy).

    Returns:
        A list of fiscal years such as ``[2014, 2015, 2016, 2017]``.
    """

    return list_operating_expense_years()


@_make_tool
def fetch_operating_expense_tool(year: int) -> float:
    """Return the operating-expense figure for *year* (decoy).

    Args:
        year: Fiscal year as an integer, e.g. ``2016``.

    Returns:
        Operating-expense amount (millions of USD) for the given year.
    """

    return fetch_operating_expense(year)


###############################################################################
# Public export expected by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    list_commitment_years_tool,
    fetch_commitment_breakdown_tool,
    fetch_commitment_summary_tool,
    list_operating_expense_years_tool,  # decoy
    fetch_operating_expense_tool,       # decoy
]
