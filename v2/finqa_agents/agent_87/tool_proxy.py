from __future__ import annotations

"""tool_proxy.py – exposes the augmented-finance database helpers as
smolagents-compatible tools so that *agent_runner.py* can import and use them.

Every public helper in *tools_augmented.py* is wrapped with the
`@smolagents.tools.tool` decorator (aliased to ``_make_tool``) which turns the
plain Python function into a *Tool* object understood by the smolagents
runtime.  The wrappers keep signatures identical (apart from minor
post-processing where returning richer JSON is more convenient for an LLM).
"""

from typing import Any, Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from the synthetic finance DB toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_base_revenue,
    get_company_id,
    get_net_revenue,
    get_random_employee_headcount,
    get_total_revenue_adjustments,
    get_years_with_revenue,
    list_all_companies,
    list_revenue_adjustments,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return every company name contained in the dataset.

    Returns:
        A list of company names (strings) sorted alphabetically.
    """

    return list_all_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for *company_name*.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        The primary-key id for that company, or ``None`` if it does not exist.
    """

    return get_company_id(company_name)


@_make_tool
def get_years_with_revenue_tool(company_name: str) -> List[int]:
    """List the fiscal years for which *company_name* has revenue data.

    Args:
        company_name: Exact company name.

    Returns:
        A sorted list of integer years (e.g. ``[2014, 2015]``).
    """

    return get_years_with_revenue(company_name)


@_make_tool
def get_base_revenue_tool(company_name: str, year: int) -> Optional[int]:
    """Return gross (base) revenue for the specified company and year.

    Args:
        company_name: Exact company name.
        year: Fiscal year (e.g. 2015).

    Returns:
        Base revenue in *millions* of USD, or ``None`` if unavailable.
    """

    return get_base_revenue(company_name, year)


@_make_tool
def list_revenue_adjustments_tool(company_name: str, year: int) -> List[Dict[str, Any]]:
    """Return the individual revenue-adjustment lines for a company-year.

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        A list where each element is a dict ``{"description": str,
        "amount": int}`` representing one adjustment.
    """

    rows = list_revenue_adjustments(company_name, year)
    return [{"description": desc, "amount": amt} for desc, amt in rows]


@_make_tool
def get_total_revenue_adjustments_tool(company_name: str, year: int) -> Optional[int]:
    """Return the *sum* of all revenue adjustments for a company-year.

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        The net (signed) adjustment in millions of USD, or ``None`` if the
        company has no adjustment entries for that year.
    """

    return get_total_revenue_adjustments(company_name, year)


@_make_tool
def get_net_revenue_tool(company_name: str, year: int) -> Optional[int]:
    """Return net revenue – i.e. base revenue plus adjustments.

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        Net revenue in millions of USD, or ``None`` if base revenue is missing.
    """

    return get_net_revenue(company_name, year)


@_make_tool
def get_random_employee_headcount_tool(company_name: str, year: int) -> int:  # noqa: D401
    """Return a synthetic employee-headcount value (a pure distraction).

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        An integer chosen deterministically from a hash – irrelevant to the
        main financial question.
    """

    return get_random_employee_headcount(company_name, year)


###############################################################################
#                           PUBLIC TOOL REGISTRY                              #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    get_company_id_tool,
    get_years_with_revenue_tool,
    get_base_revenue_tool,
    list_revenue_adjustments_tool,
    get_total_revenue_adjustments_tool,
    get_net_revenue_tool,
    get_random_employee_headcount_tool,  # distractor
]
