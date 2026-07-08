from __future__ import annotations

"""
Proxy module that exposes the *business-logic* helpers found in
``tools_augmented.py`` as *smolagents* compliant tools.

The agent_runner.py script simply imports ``TOOLS`` from this file and feeds
it into a ``ToolCallingAgent``.  Hence we only need to wrap each primitive
helper with the ``@tool`` decorator and build the list.
"""

from typing import List

# ---------------------------------------------------------------------------
# Import raw helper functions that contain the actual logic / DB access
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_major_rating_agencies as _list_major_rating_agencies,
    list_all_rating_agencies as _list_all_rating_agencies,
    list_available_years as _list_available_years,
    get_collateral_payment_for_agency as _get_collateral_payment_for_agency,
    get_total_collateral_payment_all_agencies as _get_total_collateral_payment_all_agencies,
)

# ---------------------------------------------------------------------------
# Attempt to import the real decorator from *smolagents*.  If the package is
# not installed (e.g., during static analysis), fall back to an identity shim
# so that the module can still be imported safely.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – runtime env guarantees availability

    def _make_tool(func):  # type: ignore
        """No-op stand-in for the `smolagents.tools.tool` decorator."""
        return func

# ---------------------------------------------------------------------------
# Tool wrappers – these are what the LLM can actually call
# ---------------------------------------------------------------------------

@_make_tool
def list_major_rating_agencies_tool() -> List[str]:
    """Return the names of rating agencies flagged as *major*.

    Returns:
        list[str]: For example ``["Moody's", "S&P"]``.
    """

    return _list_major_rating_agencies()


@_make_tool
def list_all_rating_agencies_tool() -> List[str]:
    """Return the names of *all* rating agencies present in the database.

    Returns:
        list[str]: Names of both major and non-major agencies.
    """

    return _list_all_rating_agencies()


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which downgrade-impact data is available."""

    return _list_available_years()


@_make_tool
def get_collateral_payment_for_agency_tool(year: int, agency_name: str, notch_level: int) -> int:
    """Return collateral / termination payment (in millions) for *one* agency.

    Args:
        year: Fiscal year (e.g. ``2012``).
        agency_name: Exact agency name (e.g. ``"Moody's"``).
        notch_level: Downgrade severity (1 = one-notch, 2 = two-notch).

    Returns:
        int: Payment amount in millions of USD.
    """

    return _get_collateral_payment_for_agency(year, agency_name, notch_level)


@_make_tool
def get_total_collateral_payment_all_agencies_tool(year: int, notch_level: int) -> int:
    """Return the *aggregate* collateral requirement across **all** agencies.

    Args:
        year: Fiscal year (e.g. ``2012``).
        notch_level: Downgrade severity (1 or 2).

    Returns:
        int: Sum of payments (millions of USD) across every agency in the DB.
    """

    return _get_total_collateral_payment_all_agencies(year, notch_level)

# ---------------------------------------------------------------------------
# The list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_major_rating_agencies_tool,
    list_all_rating_agencies_tool,
    list_available_years_tool,
    get_collateral_payment_for_agency_tool,
    get_total_collateral_payment_all_agencies_tool,
]
