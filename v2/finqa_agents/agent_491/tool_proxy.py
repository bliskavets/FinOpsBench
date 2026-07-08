from __future__ import annotations

"""Proxy module that exposes the *tools* available in this synthetic
financial environment in a form that *smolagents* can consume.

agent_runner.py expects this file to define a list called **TOOLS** whose
items are callables decorated with ``@smolagents.tools.tool``.  Each wrapper
here simply forwards the call to the real implementation that lives in
``tools_augmented.py``.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw business-logic functions we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_nol_amount,
    list_all_nols,
    list_tax_credit_carryforwards,
    get_total_tax_credits,
    sum_tax_credits_by_jurisdiction,
    list_credit_types,
)

###############################################################################
#                          TOOL WRAPPER DEFINITIONS                           #
###############################################################################

@_make_tool
def get_nol_amount_tool(as_of_date: str, jurisdiction: str) -> float:
    """Return the Net-Operating-Loss (NOL) carry-forward amount in millions USD.

    Args:
        as_of_date: Reporting date in ISO format (e.g. "2016-06-30").
        jurisdiction: Jurisdiction name or substring (case-insensitive).

    Returns:
        The NOL amount in millions of USD.
    """
    return get_nol_amount(as_of_date, jurisdiction)


@_make_tool
def list_all_nols_tool(as_of_date: str) -> List[Tuple[str, float]]:
    """List every jurisdiction’s NOL amount for the specified reporting date.

    Args:
        as_of_date: Reporting date (ISO-8601).

    Returns:
        A list of tuples ``(jurisdiction, amount_millions)``.
    """
    return list_all_nols(as_of_date)


@_make_tool
def list_tax_credit_carryforwards_tool(
    as_of_date: str, *, jurisdiction: Optional[str] = None
) -> List[Tuple[str, float]]:
    """List tax-credit carry-forwards that exist on the reporting date.

    Args:
        as_of_date: Reporting date (ISO-8601).
        jurisdiction: Optional jurisdiction filter.  If supplied, only credits
            belonging to that jurisdiction are returned; otherwise rows for
            all jurisdictions are listed.

    Returns:
        A list of tuples ``(credit_type, amount_millions)``.
    """
    return list_tax_credit_carryforwards(as_of_date, jurisdiction)


@_make_tool
def get_total_tax_credits_tool(as_of_date: str) -> float:
    """Return the aggregate amount of *all* tax-credit carry-forwards.

    Args:
        as_of_date: Reporting date (ISO-8601).

    Returns:
        Total tax-credit balance in millions USD.
    """
    return get_total_tax_credits(as_of_date)


@_make_tool
def sum_tax_credits_by_jurisdiction_tool(as_of_date: str, jurisdiction: str) -> float:
    """Return total tax-credit balance for the specified jurisdiction.

    Args:
        as_of_date: Reporting date (ISO-8601).
        jurisdiction: Jurisdiction name or substring (case-insensitive).

    Returns:
        Aggregate credit amount in millions USD.
    """
    return sum_tax_credits_by_jurisdiction(as_of_date, jurisdiction)


@_make_tool
def list_credit_types_tool(as_of_date: str) -> List[str]:
    """Return the distinct credit-type names that have balances on the date.

    Args:
        as_of_date: Reporting date (ISO-8601).

    Returns:
        List of credit-type names.
    """
    return list_credit_types(as_of_date)


###############################################################################
#                        LIST OF TOOLS EXPOSED TO AGENT                       #
###############################################################################

TOOLS = [
    get_nol_amount_tool,
    list_all_nols_tool,
    list_tax_credit_carryforwards_tool,
    get_total_tax_credits_tool,
    sum_tax_credits_by_jurisdiction_tool,
    list_credit_types_tool,
]
