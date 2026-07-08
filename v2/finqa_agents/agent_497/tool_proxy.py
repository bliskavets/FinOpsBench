from __future__ import annotations

"""tool_proxy.py

A thin wrapper that exposes the helper functions defined in *tools_augmented.py*
through the `@tool` decorator provided by HuggingFace *smolagents* so that they
can be consumed by *agent_runner.py*.

The file defines a public variable `TOOLS` – a list with **all** decorated tool
functions – exactly what `agent_runner.py` imports and passes to the
`ToolCallingAgent` constructor.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_asset_categories,
    get_amortisation_years,
    get_amortisation_expense,
    search_credit_facilities,
    get_facility_limits,
    convert_to_millions,
    get_latest_limit_before,
)

###############################################################################
# Wrapper functions – each augmented‐tool gets a doc-string-rich proxy
###############################################################################

@_make_tool
def list_asset_categories_tool(finite_life_only: bool = True) -> List[Tuple[int, str]]:
    """Return intangible-asset category identifiers and names.

    Args:
        finite_life_only (bool, optional): When ``True`` (default), restrict the
            result to *finite-lived* categories.  Set to ``False`` to retrieve
            **all** categories.

    Returns:
        List[Tuple[int, str]]: Sorted list of ``(category_id, name)`` tuples.
    """

    return list_asset_categories(finite_life_only)


@_make_tool
def get_amortisation_years_tool(category_id: int) -> List[int]:
    """List fiscal years for which amortisation data exists for a category.

    Args:
        category_id (int): Identifier obtained from
            :pyfunc:`list_asset_categories_tool`.

    Returns:
        List[int]: Sorted list of fiscal years (e.g. ``[2010, 2011, 2012]``).
    """

    return get_amortisation_years(category_id)


@_make_tool
def get_amortisation_expense_tool(category_id: int, year: int) -> float:
    """Return the amortisation expense in **millions of USD**.

    Args:
        category_id (int): Intangible-asset category identifier.
        year (int): Fiscal year (e.g., ``2010``).

    Returns:
        float: Expense expressed in millions of USD.
    """

    return get_amortisation_expense(category_id, year)


@_make_tool
def search_credit_facilities_tool(keyword: str) -> List[Tuple[int, str]]:
    """Search credit-facility names for a case-insensitive keyword.

    Args:
        keyword (str): Sub-string to look for, e.g. ``"revolving"``.

    Returns:
        List[Tuple[int, str]]: Matching ``(facility_id, name)`` tuples.
    """

    return search_credit_facilities(keyword)


@_make_tool
def get_facility_limits_tool(facility_id: int) -> List[Tuple[str, float, str]]:
    """Return every recorded limit row for a credit facility.

    Args:
        facility_id (int): Facility identifier.

    Returns:
        List[Tuple[str, float, str]]: ``(as_of_date, amount, magnitude)`` where
        *magnitude* is ``"million"`` or ``"billion"``.
    """

    return get_facility_limits(facility_id)


@_make_tool
def convert_to_millions_tool(amount: float, magnitude: str) -> float:
    """Convert a numeric amount + magnitude into millions of USD.

    Args:
        amount (float): Numeric part (e.g., ``2.5``).
        magnitude (str): Either ``"million"`` or ``"billion"`` (case-insensitive).

    Returns:
        float: Equivalent amount expressed in millions of USD.
    """

    return convert_to_millions(amount, magnitude)


@_make_tool
def get_latest_limit_before_tool(facility_id: int, as_of_date_iso: str) -> float:
    """Return the facility limit (in millions) effective on or before a date.

    Args:
        facility_id (int): Credit-facility identifier.
        as_of_date_iso (str): ISO date string ``YYYY-MM-DD``.

    Returns:
        float: Limit expressed in millions of USD.
    """

    return get_latest_limit_before(facility_id, as_of_date_iso)

###############################################################################
# Public list of tools expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_asset_categories_tool,
    get_amortisation_years_tool,
    get_amortisation_expense_tool,
    search_credit_facilities_tool,
    get_facility_limits_tool,
    convert_to_millions_tool,
    get_latest_limit_before_tool,
]
