from __future__ import annotations

"""tool_proxy.py

This file exposes a collection of thin wrappers around the domain-specific
functions defined in *tools_augmented.py*.  Each wrapper is decorated with
``@_make_tool`` from *smolagents*, turning it into a JSON-callable tool that a
*smolagents* ``ToolCallingAgent`` can invoke.  The set of exported wrappers is
assembled into the list **TOOLS** which is imported by *agent_runner.py*.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    get_company_id,
    get_goodwill_balance,
    get_goodwill_opening_balance,
    get_goodwill_closing_balance,
    compute_percentage_change,
    list_goodwill_movements,  # distractor
)

###############################################################################
# Primary task tools
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of all company names.

    Returns:
        List[str]: Every company name present in the synthetic database.
    """

    return list_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: Exact company name as returned by
            ``list_companies_tool``.
    Returns:
        int: Primary-key value inside the database.
    """

    return get_company_id(company_name)


@_make_tool
def get_goodwill_balance_tool(company_name: str, snapshot_date: str) -> int:
    """Return goodwill gross carrying amount on a specific balance-sheet date.

    Args:
        company_name: Company for which to retrieve the goodwill balance.
        snapshot_date: Date in ISO format ``YYYY-MM-DD``.
    Returns:
        int: Goodwill balance expressed in *thousands* of USD.
    """

    return get_goodwill_balance(company_name, snapshot_date=snapshot_date)


@_make_tool
def get_goodwill_opening_balance_tool(company_name: str, year: int) -> int:
    """Return goodwill *opening* balance for the specified fiscal year.

    Args:
        company_name: Company name.
        year: Fiscal year (e.g., ``2015``).
    Returns:
        int: Opening balance (*thousands* of USD).
    """

    return get_goodwill_opening_balance(company_name, year)


@_make_tool
def get_goodwill_closing_balance_tool(company_name: str, year: int) -> int:
    """Return goodwill *closing* balance for the specified fiscal year.

    Args:
        company_name: Company name.
        year: Fiscal year (e.g., ``2016``).
    Returns:
        int: Closing balance (*thousands* of USD).
    """

    return get_goodwill_closing_balance(company_name, year)


@_make_tool
def compute_percentage_change_tool(
    start_amount: int, end_amount: int, decimals: int = 1
) -> str:
    """Compute the percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount: Starting numeric value.
        end_amount: Ending numeric value.
        decimals: Number of decimal places to include (default ``1``).
    Returns:
        str: Percentage change formatted like ``"3.4%"``.
    """

    return compute_percentage_change(start_amount, end_amount, decimals=decimals)

###############################################################################
# Supplementary / distraction tool – not required for the optimal solution
###############################################################################


@_make_tool
def list_goodwill_movements_tool(
    company_name: str, start_date: str, end_date: str
) -> List[Dict]:
    """Return granular goodwill movement entries (mostly a distraction).

    Args:
        company_name: Company whose movements we want to list.
        start_date: Start date (``YYYY-MM-DD``).
        end_date: End date (``YYYY-MM-DD``).
    Returns:
        List[Dict]: Each dict contains ``movement_date``, ``amount_thousands``
            and ``reason`` keys.
    """

    return list_goodwill_movements(company_name, start_date=start_date, end_date=end_date)

###############################################################################
# Registry consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    get_goodwill_balance_tool,
    get_goodwill_opening_balance_tool,
    get_goodwill_closing_balance_tool,
    compute_percentage_change_tool,
    list_goodwill_movements_tool,  # distractor
]

__all__ = ["TOOLS"]