from __future__ import annotations

"""tool_proxy.py

This module provides the @_make_tool-decorated wrappers expected by
`agent_runner.py`.  Each wrapper merely forwards the call to the real helper
implemented in `tools_augmented.py`, but exposes a rich docstring so that the
*smolagents* library can auto-generate JSON schemas for tool invocation.

The public constant `TOOLS` – a list of the six tool objects – is what
`agent_runner.py` imports and passes to the `ToolCallingAgent`.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (actual business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarter_end_date,
    get_previous_quarter_end_date,
    list_investor_types,
    list_available_quarter_ends,
    get_balances_by_investor,
    get_total_balance_millions,
)

# ---------------------------------------------------------------------------
# Light-weight wrappers – only add the @_make_tool decorator and docstrings
# ---------------------------------------------------------------------------


@_make_tool
def get_quarter_end_date_tool(year: int, quarter: int) -> str:  # noqa: D401
    """Return the ISO date (YYYY-MM-DD) representing the last day of the
    requested *calendar quarter*.

    Args:
        year: Four-digit calendar year (e.g. ``2012``).
        quarter: Quarter number (``1`` through ``4``).

    Returns:
        ISO-formatted date string, e.g. ``"2012-03-31"``.
    """

    return get_quarter_end_date(year, quarter)


@_make_tool
def get_previous_quarter_end_date_tool(iso_date: str) -> str:  # noqa: D401
    """Given a quarter-end *iso_date*, return the ISO date of the immediately
    preceding quarter that exists in the warehouse.

    Args:
        iso_date: ISO-formatted quarter-end date present in the DB.

    Returns:
        ISO-formatted date string for the previous quarter end.
    """

    return get_previous_quarter_end_date(iso_date)


@_make_tool
def list_investor_types_tool() -> List[str]:
    """List every investor-type label contained in the warehouse.

    Returns:
        Sorted list of investor names (e.g. ``["FNMA", "GNMA", …]``).
    """

    return list_investor_types()


@_make_tool
def list_available_quarter_ends_tool() -> List[str]:
    """Return all quarter-end cut-off dates present in the DB.

    Returns:
        List of ISO-formatted dates in ascending order.
    """

    return list_available_quarter_ends()


@_make_tool
def get_balances_by_investor_tool(vintage_year: int, quarter_end_iso: str) -> Dict[str, int]:
    """Retrieve unresolved claim balances split by investor.

    Args:
        vintage_year: Loan-origination vintage year (e.g. ``2007``).
        quarter_end_iso: Quarter-end ISO date (e.g. ``"2012-03-31"``).

    Returns:
        Mapping ``{investor_name: balance_millions}``.
    """

    return get_balances_by_investor(vintage_year, quarter_end_iso)


@_make_tool
def get_total_balance_millions_tool(vintage_year: int, quarter_end_iso: str) -> int:
    """Return the *total* unresolved balance (in millions of USD) for the
    specified combination of *vintage_year* and *quarter_end_iso*.

    Args:
        vintage_year: Loan-origination vintage year.
        quarter_end_iso: Quarter-end ISO date.

    Returns:
        Aggregate balance expressed in millions of dollars.
    """

    return get_total_balance_millions(vintage_year, quarter_end_iso)


# ---------------------------------------------------------------------------
# Public tool registry – imported by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_quarter_end_date_tool,
    get_previous_quarter_end_date_tool,
    list_investor_types_tool,
    list_available_quarter_ends_tool,
    get_balances_by_investor_tool,
    get_total_balance_millions_tool,
]
