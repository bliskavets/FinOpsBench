from __future__ import annotations

"""Proxy module that exposes the *real* finance-database helpers as
`smolagents`-compatible tools.

The functions are thin wrappers around the implementations living in
`tools_augmented.py`.  They do **not** add any extra logic – their sole
purpose is to let `smolagents` discover the function signature & docstring
so that an LLM can call them via the JSON-based tool interface.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business logic
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    list_fiscal_years_for_company,
    get_revenue,
    compare_revenues,
    get_highest_revenue_across_all_companies,
    pretty_print_company_financials,
)

###############################################################################
#                             Tool definitions                               #
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the synthetic finance database.

    Args:
    Returns:
        Alphabetically sorted list of company names.
    """

    return list_companies()


@_make_tool
def list_fiscal_years_for_company_tool(company_name: str) -> List[int]:
    """Return every fiscal year that has an income statement for *company_name*.

    Args:
        company_name: Canonical company name as stored in the DB (case-sensitive).
    Returns:
        Sorted list of fiscal years (e.g. ``[2009, 2010, 2011]``).
    """

    return list_fiscal_years_for_company(company_name)


@_make_tool
def get_revenue_tool(company_name: str, fiscal_year: int) -> float:
    """Fetch the revenue figure for *company_name* in *fiscal_year*.

    Args:
        company_name: Company whose revenue we want.
        fiscal_year:  Year of interest.
    Returns:
        Revenue amount as a float (same unit as stored in DB).
    """

    return get_revenue(company_name, fiscal_year)


@_make_tool
def compare_revenues_tool(company_name: str, year1: int, year2: int) -> Tuple[int, float]:
    """Compare revenues of two fiscal years for the given company.

    Args:
        company_name: Company in question.
        year1: First fiscal year.
        year2: Second fiscal year.
    Returns:
        Tuple ``(winning_year, higher_revenue)`` where *winning_year* is the
        year with the higher revenue (earlier year wins ties).
    """

    return compare_revenues(company_name, year1, year2)


###############################################################################
#                       Additional / distraction tools                       #
###############################################################################

@_make_tool
def get_highest_revenue_across_all_companies_tool() -> Tuple[str, int, float]:
    """Return the (company, year, revenue) corresponding to the highest revenue
    found **globally** in the database.

    Note: This is *not* the correct path for the scenario question (which is
    specific to Aon) but is exposed to mirror the full toolbox.
    """

    return get_highest_revenue_across_all_companies()


@_make_tool
def pretty_print_company_financials_tool(company_name: str) -> str:
    """Return a formatted multi-line string with a mini income statement for the
    given company.  Primarily useful for debugging / inspection.

    Args:
        company_name: Target company.
    Returns:
        Human-readable string representation of the revenues stored for that
        company.
    """

    return pretty_print_company_financials(company_name)


###############################################################################
# Export list for agent_runner.py                                            #
###############################################################################

TOOLS = [
    list_companies_tool,
    list_fiscal_years_for_company_tool,
    get_revenue_tool,
    compare_revenues_tool,
    get_highest_revenue_across_all_companies_tool,
    pretty_print_company_financials_tool,
]
