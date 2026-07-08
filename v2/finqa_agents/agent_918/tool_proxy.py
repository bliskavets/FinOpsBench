from __future__ import annotations

"""tool_proxy.py
This file exposes HuggingFace *smolagents* compatible wrappers around the
helper functions defined in ``tools_augmented.py``.  Every wrapper is
annotated with ``@_make_tool`` so that *smolagents* can automatically derive
its JSON schema.  The list ``TOOLS`` is what ``agent_runner.py`` imports and
feeds to the ``ToolCallingAgent``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_partners,
    get_partner_id,
    get_partner_revenue_by_category_and_year,
    get_company_total_revenue,
    get_total_revenue_by_category,
    get_quarterly_revenue,
)

###############################################################################
# Core tools (required for the reference solution)                            #
###############################################################################


@_make_tool
def list_all_partners_tool() -> List[str]:
    """Return an alphabetic list of every collaboration partner stored
    in the database.

    Args:
    Returns:
        List[str]: Partner names sorted alphabetically.
    """
    return list_all_partners()


@_make_tool
def get_partner_id_tool(partner_name: str) -> Optional[int]:
    """Resolve a partner's *name* to its internal numeric identifier.

    Args:
        partner_name (str): Human-readable partner name (case-insensitive).

    Returns:
        int | None: The partner id if found, otherwise **None**.
    """
    return get_partner_id(partner_name)


@_make_tool
def get_partner_revenue_by_category_and_year_tool(
    partner_id: int,
    category_name: str,
    fiscal_year: int,
) -> Optional[float]:
    """Aggregate revenue (in millions USD) for a partner / category / year.

    Args:
        partner_id (int): Numeric identifier obtained via ``get_partner_id_tool``.
        category_name (str): Revenue category such as "collaboration".
        fiscal_year (int): Four-digit fiscal year (e.g. 2009).

    Returns:
        float | None: Revenue amount in millions USD, or **None** if no data.
    """
    return get_partner_revenue_by_category_and_year(partner_id, category_name, fiscal_year)


@_make_tool
def get_company_total_revenue_tool(year: int) -> Optional[float]:
    """Return the company's *total* revenue for a given fiscal year.

    Args:
        year (int): Fiscal year (e.g. 2009).

    Returns:
        float | None: Total revenue in millions USD, or **None** if unavailable.
    """
    return get_company_total_revenue(year)

###############################################################################
# Auxiliary / distraction tools – not required for the optimal reasoning path #
###############################################################################


@_make_tool
def get_total_revenue_by_category_tool(year: int, category_name: str) -> Optional[float]:
    """Company-wide revenue for the specified category and year.

    Args:
        year (int): Fiscal year.
        category_name (str): Revenue category name (e.g. "technology licensing").

    Returns:
        float | None: Aggregated revenue in millions USD, or **None** if no data.
    """
    return get_total_revenue_by_category(year, category_name)


@_make_tool
def get_quarterly_revenue_tool(year: int, quarter: int) -> float:
    """Return total revenue for all categories within a single fiscal quarter.

    Args:
        year (int): Fiscal year.
        quarter (int): Fiscal quarter (1-4).

    Returns:
        float: Revenue amount in millions USD (0.0 if no matching rows).
    """
    return get_quarterly_revenue(year, quarter)

###############################################################################
# Export list                                                                 #
###############################################################################

TOOLS = [
    list_all_partners_tool,
    get_partner_id_tool,
    get_partner_revenue_by_category_and_year_tool,
    get_company_total_revenue_tool,
    get_total_revenue_by_category_tool,  # decoy
    get_quarterly_revenue_tool,          # decoy
]
