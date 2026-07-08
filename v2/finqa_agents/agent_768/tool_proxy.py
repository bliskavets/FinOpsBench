"""tool_proxy.py – thin wrapper exposing domain helpers as *smolagents* tools.

Each function from tools_augmented.py is wrapped with the
`@smolagents.tools.tool` decorator so that a ToolCallingAgent can invoke it.
The decorated callables are collected into the TOOLS list, which
agent_runner.py imports.
"""

from __future__ import annotations

from typing import List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from the synthetic environment
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    get_company_id,
    get_eps,
    get_share_count,
    get_reported_financial_metric,
    list_metrics_for_year,
    get_reported_net_income,
)

# ---------------------------------------------------------------------------
# smolagents decorator – turns plain functions into tools
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapped helpers – their signatures mirror the underlying implementations
###############################################################################


@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return the names of all companies stored in the database.

    Args:
    Returns:
        A list of company names (strings) ordered by their internal ID.
    """

    return list_available_companies()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name into its internal numeric identifier.

    Args:
        company_name: Exact name of the company as stored in the DB.
    Returns:
        Integer company_id corresponding to *company_name*.
    """

    return get_company_id(company_name)


@_make_tool
def get_eps_tool(company_id: int, fiscal_year: int, eps_type: str = "basic") -> float:
    """Return the company's earnings-per-share for a given year.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Four-digit fiscal year (e.g., 2007).
        eps_type: Either "basic" or "diluted" (defaults to "basic").
    Returns:
        EPS expressed in U.S. dollars per share (float).
    """

    return get_eps(company_id, fiscal_year, eps_type=eps_type)


@_make_tool
def get_share_count_tool(
    company_id: int, fiscal_year: int, share_type: str = "basic"
) -> float:
    """Return the weighted-average share count (in millions) for a year.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Four-digit fiscal year.
        share_type: Either "basic" or "diluted" (defaults to "basic").
    Returns:
        Share count in **millions of shares** (float).
    """

    return get_share_count(company_id, fiscal_year, share_type=share_type)


@_make_tool
def get_reported_financial_metric_tool(
    company_id: int, fiscal_year: int, metric_name: str
) -> Optional[float]:
    """Fetch a stored financial metric when it exists.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Four-digit fiscal year.
        metric_name: Name of the metric (e.g., "net_income", "total_revenue").
    Returns:
        The metric value (float) when present; otherwise **None**.
    """

    return get_reported_financial_metric(company_id, fiscal_year, metric_name)


@_make_tool
def list_metrics_for_year_tool(company_id: int, fiscal_year: int) -> List[str]:
    """Return all metric names recorded for the company in the specified year.

    Args:
        company_id: Internal numeric identifier of the company whose metrics
            should be listed.
        fiscal_year: Four-digit fiscal year (e.g., 2007) for which to list
            stored metric names.
    Returns:
        A list of metric names (strings) available for the given company and
        year.
    """

    return list_metrics_for_year(company_id, fiscal_year)


@_make_tool
def get_reported_net_income_tool(company_id: int, fiscal_year: int) -> Optional[float]:
    """Return the net-income metric for a particular year, if stored.

    Args:
        company_id: Internal numeric identifier of the company.
        fiscal_year: Four-digit fiscal year of interest.
    Returns:
        Net income expressed in **millions of U.S. dollars** when available;
        otherwise **None**.
    """

    return get_reported_net_income(company_id, fiscal_year)

###############################################################################
# List of tools imported by agent_runner.py
###############################################################################

TOOLS = [
    list_available_companies_tool,
    get_company_id_tool,
    get_eps_tool,
    get_share_count_tool,
    get_reported_financial_metric_tool,
    list_metrics_for_year_tool,
    get_reported_net_income_tool,
]
