from __future__ import annotations

"""tool_proxy.py – glue layer between *tools_augmented.py* and *smolagents*
-----------------------------------------------------------------------------
This module exposes the same logical operations that exist in
*tools_augmented.py* but wraps each of them with the `@tool` decorator from
Hugging-Face's *smolagents* package so that they can be invoked by a
`ToolCallingAgent` at run-time.

Every wrapped function contains a fully-specified Google-style docstring so
that *smolagents* can auto-generate a JSON schema for tool calling.  The
wrapped callables are collected in the list `TOOLS`, which is what
`agent_runner.py` imports and feeds to the agent.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Raw domain-specific helpers (imported from the synthetic environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_company_by_keyword,
    get_exit_cost_payment_ids,
    get_payment_year,
    get_payment_amount,
    get_asset_impairment_for_year,  # distractor – not required for the answer
)

###############################################################################
# Wrapped tool functions – **all arguments MUST be documented**               #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the alphabetically-sorted list of company names present.

    Args:
        None

    Returns:
        List[str]: Alphabetically-sorted list of all company names that exist in
        the underlying SQLite database.
    """

    return list_companies()


@_make_tool
def find_company_by_keyword_tool(keyword: str) -> List[Tuple[int, str]]:
    """Find companies whose name contains *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to search for inside company names.  The match
            is performed in a case-insensitive fashion.

    Returns:
        List[Tuple[int, str]]: A list of `(company_id, company_name)` tuples
        whose names contain the supplied keyword.
    """

    return find_company_by_keyword(keyword)


@_make_tool
def get_exit_cost_payment_ids_tool(company_id: int, start_year: int, end_year: int) -> List[int]:
    """Return record-IDs of exit-cost cash-payment rows for a company.

    Args:
        company_id (int): Internal identifier of the company of interest.
        start_year (int): First calendar year in the *inclusive* range.
        end_year (int): Last calendar year in the *inclusive* range.

    Returns:
        List[int]: Primary-key identifiers of all payment records that satisfy
        the filter, sorted by year ascending.
    """

    return get_exit_cost_payment_ids(company_id, start_year, end_year)


@_make_tool
def get_payment_year_tool(payment_id: int) -> int:
    """Given a payment record, return its calendar year.

    Args:
        payment_id (int): Primary-key identifier of the payment record as
            returned by `get_exit_cost_payment_ids_tool`.

    Returns:
        int: Calendar year (e.g., 2015).
    """

    return get_payment_year(payment_id)


@_make_tool
def get_payment_amount_tool(payment_id: int) -> int:
    """Return the cash-payment amount for *payment_id* (in millions USD).

    Args:
        payment_id (int): Primary-key identifier of the payment record as
            returned by `get_exit_cost_payment_ids_tool`.

    Returns:
        int: Cash-payment amount expressed in *millions* of U.S. dollars.
    """

    return get_payment_amount(payment_id)


@_make_tool
def get_asset_impairment_for_year_tool(company_id: int, year: int) -> int:
    """Return the asset-impairment charge for a company/year (distractor).

    Args:
        company_id (int): Internal identifier of the company.
        year (int): Fiscal year.

    Returns:
        int: Asset-impairment amount in millions of USD.  This tool is exposed
        mainly as a distractor and is *not* required to solve the main task.
    """

    return get_asset_impairment_for_year(company_id, year)


###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    list_companies_tool,
    find_company_by_keyword_tool,
    get_exit_cost_payment_ids_tool,
    get_payment_year_tool,
    get_payment_amount_tool,
    get_asset_impairment_for_year_tool,
]