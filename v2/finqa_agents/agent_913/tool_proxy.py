from __future__ import annotations
"""tool_proxy.py
=================
Expose the domain-specific helpers contained in *tools_augmented.py* as
`smolagents.Tool` objects so that they can be consumed by `agent_runner.py`.

Each helper is wrapped with the `@tool` decorator from *smolagents*, thereby
producing a callable that carries the metadata required for structured tool
calls.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_company_credit_facilities,
    facilities_maturing_in,
    get_facility_overview,
    get_loc_percentage,
    get_total_drawn_amount,
    compute_loc_sub_limit_million,
)

###############################################################################
# Public wrappers (every parameter **must** be documented for smolagents)
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the names of **all** companies contained in the finance DB.

    Args:
        None
    Returns:
        A list of company names as strings.
    """

    return list_companies()


@_make_tool
def list_company_credit_facilities_tool(company_name: str, active_only: bool = True) -> List[str]:
    """Return the *facility codes* belonging to a company.

    Args:
        company_name: Exact company name as stored in the database (for example
            ``"Entergy Texas, Inc."``).
        active_only : When **True** (default) include only facilities whose
            ``is_active`` flag equals 1.
    Returns:
        A list of facility codes (strings) that belong to the specified
        company.
    """

    return list_company_credit_facilities(company_name, active_only=active_only)


@_make_tool
def facilities_maturing_in_tool(company_name: str, year: int) -> List[str]:
    """List facility codes whose maturity falls within the specified calendar year.

    Args:
        company_name: Exact company name as returned by
            ``list_companies_tool``.
        year        : Four-digit calendar year (e.g. ``2021``) against which
            the maturity date is matched (``YYYY-??-??``).
    Returns:
        A list of facility codes (strings) maturing in the given year.
    """

    return facilities_maturing_in(company_name, year)


@_make_tool
def get_facility_overview_tool(facility_code: str) -> Dict[str, str | int]:
    """Return descriptive attributes for a credit facility.

    Args:
        facility_code: Unique short identifier of the facility (e.g.
            ``"CF2021AUG"``).

    Returns:
        A dictionary with keys ``description, currency, commitment_million,
        start_date, maturity_date, is_active``.
    """

    return get_facility_overview(facility_code)


@_make_tool
def get_loc_percentage_tool(facility_code: str, as_of_date: Optional[str] = None) -> int:
    """Return the LOC sub-limit percentage applicable to the facility.

    Args:
        facility_code: Unique identifier of the credit facility.
        as_of_date   : Optional ``YYYY-MM-DD`` string. When supplied, the rule
            that was in force **on or before** this date is returned. If
            omitted, the latest available rule is used.
    Returns:
        Integer percentage (0–100) representing the maximum portion of the
        commitment that may be issued as letters of credit.
    """

    return get_loc_percentage(facility_code, as_of_date=as_of_date)


@_make_tool
def get_total_drawn_amount_tool(facility_code: str) -> int:
    """Return the aggregate amount already drawn (in millions).

    Args:
        facility_code: Unique identifier of the credit facility whose draw
            history is queried.
    Returns:
        Total draw amount expressed in *millions* of the facility's currency.
    """

    return get_total_drawn_amount(facility_code)


@_make_tool
def compute_loc_sub_limit_million_tool(facility_code: str) -> int:
    """One-shot helper that multiplies commitment by LOC percentage.

    Args:
        facility_code: Unique identifier of the credit facility.
    Returns:
        The LOC sub-limit expressed in *millions* of USD.
    """

    return compute_loc_sub_limit_million(facility_code)


###############################################################################
# Export list expected by agent_runner.py
###############################################################################

TOOLS = [
    list_companies_tool,
    list_company_credit_facilities_tool,
    facilities_maturing_in_tool,
    get_facility_overview_tool,
    get_loc_percentage_tool,
    get_total_drawn_amount_tool,  # intentionally exposed despite being irrelevant
    compute_loc_sub_limit_million_tool,
]
