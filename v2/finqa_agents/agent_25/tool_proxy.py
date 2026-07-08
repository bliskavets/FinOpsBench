from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes the exact same helper–functions that exist in
``tools_augmented.py`` but wrapped with the ``@tool`` decorator provided by
*smolagents* so that they can be consumed by a ``ToolCallingAgent``.

The agent-runner shipped with the synthetic environment imports the symbolic
name ``TOOLS`` from this module.  Keep that public contract intact:  ``TOOLS``
*MUST* be a **flat list** of the decorated callables (not of raw functions nor
of anything else).
"""

from typing import List, Dict, Any  # noqa: F401 – useful for type hints / docstrings

from tools_augmented import (
    list_available_years,
    get_backlog_amount,
    get_companywide_backlog_amount,
    # -------------------- noisy helpers -----------------------------------
    get_contract_awards_value,
    get_employee_headcount,
    list_segments,
)

from smolagents.tools import tool as _make_tool

###############################################################################
#                       Wrappers around domain helpers                        #
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return the fiscal years for which backlog data are present.

    Args:
    Returns:
        A **sorted** list of integer years (e.g. ``[2016, 2017, 2018]``).
    """

    return list_available_years()


@_make_tool
def get_backlog_amount_tool(segment: str, year: int, category: str) -> float:
    """Return backlog amount for *segment*, *year* and *category*.

    Args:
        segment: Business segment name (e.g., "Ingalls").
        year:    Fiscal year, e.g., ``2017``.
        category: Either ``"funded"`` or ``"unfunded"`` (case-insensitive).

    Returns:
        Backlog amount in **millions of USD**.
    """

    return get_backlog_amount(segment, year, category)


@_make_tool
def get_companywide_backlog_amount_tool(year: int, category: str) -> float:
    """Return company-wide backlog amount for a given *year* and *category*.

    Args:
        year:     Fiscal year, e.g., 2017.
        category: Either ``"funded"`` or ``"unfunded"`` (case-insensitive).

    Returns:
        Backlog amount in millions of USD.
    """

    return get_companywide_backlog_amount(year, category)


# ------------------------------- noise tools --------------------------------

@_make_tool
def get_contract_awards_value_tool(segment: str, year: int) -> float:
    """Return the *contract awards* value for a segment and year (noise).

    Args:
        segment: Segment name.
        year:    Fiscal year.

    Returns:
        Contract award value in millions of USD (``0.0`` if none exists).
    """

    return get_contract_awards_value(segment, year)


@_make_tool
def get_employee_headcount_tool(segment: str, year: int) -> int:
    """Return employee headcount for *segment* and *year* (noise).

    Args:
        segment: Segment name.
        year:    Fiscal year.

    Returns:
        Employee headcount as integer.  Returns 0 when data are missing.
    """

    return get_employee_headcount(segment, year)


@_make_tool
def list_segments_tool() -> List[str]:
    """Return an alphabetically-sorted list of all business segments.

    Args:
    Returns:
        A list of segment names (strings).
    """

    return list_segments()


###############################################################################
#                         Public list consumed by runner                      #
###############################################################################

TOOLS = [
    list_available_years_tool,
    get_backlog_amount_tool,
    get_companywide_backlog_amount_tool,
    # --- noise helpers -----------------------------------------------------
    get_contract_awards_value_tool,
    get_employee_headcount_tool,
    list_segments_tool,
]