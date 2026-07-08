from __future__ import annotations

"""Tool-proxy layer that exposes the domain helpers from *tools_augmented.py*
via the @_make_tool decorator expected by *smolagents*.

The list `TOOLS` is imported by *agent_runner.py* and therefore **must**
collect every decorated function we define here.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers implemented in the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    list_all_peer_groups,
    get_company_cumulative_return,
    get_peer_group_members,
    get_peer_group_average_cumulative_return,
    get_random_financial_quote,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically sorted list of **all** company names present in the database."""

    return list_all_companies()


@_make_tool
def list_all_peer_groups_tool() -> List[str]:
    """Return an alphabetically sorted list of **all** peer-group names present in the database."""

    return list_all_peer_groups()


@_make_tool
def get_company_cumulative_return_tool(company_name: str, year: int) -> Optional[float]:
    """Return the $100-based cumulative total-return for *company_name* at the end of *year*.

    Args:
        company_name: Exact (case-insensitive) company name – e.g. ``"cme group inc."``.
        year: Four-digit fiscal year – e.g. ``2010``.

    Returns:
        The cumulative-return value, or ``None`` if the record does not exist.
    """

    return get_company_cumulative_return(company_name, year)


@_make_tool
def get_peer_group_members_tool(group_name: str, year: int) -> List[str]:
    """List all companies that belong to *group_name* during *year*.

    Args:
        group_name: Name of the peer group – e.g. ``"new peer group"``.
        year: Fiscal year for which membership should be evaluated.

    Returns:
        Alphabetically sorted list with the member-company names. May be empty.
    """

    return get_peer_group_members(group_name, year)


@_make_tool
def get_peer_group_average_cumulative_return_tool(group_name: str, year: int) -> Optional[float]:
    """Compute the arithmetic mean of cumulative returns for all members of *group_name* in *year*.

    Args:
        group_name: Peer-group name.
        year: Fiscal year of interest.

    Returns:
        The average cumulative-return value, or ``None`` if unavailable.
    """

    return get_peer_group_average_cumulative_return(group_name, year)


# ------------------------------ Fun / noise ---------------------------------
@_make_tool
def get_random_financial_quote_tool() -> str:
    """Return a random Wall-Street quote (useful only for entertainment)."""

    return get_random_financial_quote()


###############################################################################
#                          Aggregate all tools here                          #
###############################################################################

TOOLS = [
    list_all_companies_tool,
    list_all_peer_groups_tool,
    get_company_cumulative_return_tool,
    get_peer_group_members_tool,
    get_peer_group_average_cumulative_return_tool,
    get_random_financial_quote_tool,
]
