from __future__ import annotations

"""tool_proxy.py

This file exposes a *TOOLS* list that can be consumed by *smolagents* so the
LLM may call into the domain-specific helper functions defined in
*tools_augmented.py*.

Each helper is wrapped with the ``@tool`` decorator from *smolagents.tools* so
that the JSON schema describing its signature is automatically derived.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_report_types,
    list_years,
    get_annual_report_id,
    get_balance_sheet_amount,
    calculate_percentage_change,
    # ---- decoy helpers ---------------------------------------------------
    list_quarterly_report_ids,
    get_income_statement_amount,
)

###############################################################################
# ---------------------------  CORE TOOL WRAPPERS  ---------------------------
###############################################################################


@_make_tool
def list_report_types_tool() -> List[str]:
    """Return the distinct report types present in the database.

    Examples include ``"annual"`` and quarterly variants such as
    ``"quarter_Q4"``.

    Returns:
        A list of strings identifying the available report types.
    """

    return list_report_types()


@_make_tool
def list_years_tool(report_type: str = "annual") -> List[int]:
    """List the years for which *report_type* filings exist.

    Args:
        report_type: The kind of report you are interested in (default
            ``"annual"``).

    Returns:
        A sorted list of four-digit integer years – e.g. ``[2008, 2009]``.
    """

    return list_years(report_type)


@_make_tool
def get_annual_report_id_tool(year: int) -> int:
    """Fetch the internal ``report_id`` for the annual report of *year*.

    Args:
        year: Four-digit fiscal year (e.g. ``2009``).

    Returns:
        The integer ``report_id`` corresponding to that year's annual filing.
    """

    return get_annual_report_id(year)


@_make_tool
def get_balance_sheet_amount_tool(report_id: int, item_name: str) -> int:
    """Return the dollar amount for *item_name* on the balance sheet.

    Args:
        report_id: Identifier of the report that contains the balance-sheet
            data.
        item_name: Name of the balance-sheet line item you wish to retrieve
            (e.g. ``"redeemable_noncontrolling_interests"``).

    Returns:
        Whole-dollar amount stored in the database for the requested item.
    """

    return get_balance_sheet_amount(report_id, item_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    The calculation follows the standard formula ``(new−old)/old × 100``.

    Args:
        old_value: Starting numeric value.
        new_value: Ending numeric value.

    Returns:
        Percentage change expressed as a float (e.g. ``6.3`` for 6.3 %).
    """

    return calculate_percentage_change(old_value, new_value)

###############################################################################
# ---------------------------  DECOY / NOISE TOOLS  --------------------------
###############################################################################

@_make_tool
def list_quarterly_report_ids_tool(year: int) -> List[int]:
    """Return ``report_id`` values for all quarterly reports of *year*.

    This utility is **not** required for solving the main task; it exists to
    increase the reasoning search-space for the agent.

    Args:
        year: Four-digit fiscal year.

    Returns:
        A list of integer ``report_id`` identifiers.
    """

    return list_quarterly_report_ids(year)


@_make_tool
def get_income_statement_amount_tool(report_id: int, item_name: str) -> int:
    """Fetch an income-statement figure for the given *report_id*.

    Another distraction tool – irrelevant to the RNCI calculation.

    Args:
        report_id: Identifier of the report.
        item_name: Income-statement line item (e.g. ``"net_income"``).

    Returns:
        Whole-dollar amount stored for the requested item.
    """

    return get_income_statement_amount(report_id, item_name)

###############################################################################
# -------------------------------  EXPORT  -----------------------------------
###############################################################################

TOOLS = [
    list_report_types_tool,
    list_years_tool,
    get_annual_report_id_tool,
    get_balance_sheet_amount_tool,
    calculate_percentage_change_tool,
    # decoys
    list_quarterly_report_ids_tool,
    get_income_statement_amount_tool,
]
