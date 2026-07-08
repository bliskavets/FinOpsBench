from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This module serves as an adapter between *agent_runner.py* (which expects a
list named ``TOOLS``) and the raw Python helper functions defined in
``tools_augmented.py``.  Each helper is wrapped with the
``@smolagents.tools.tool`` decorator so that a *smolagents* ``ToolCallingAgent``
can invoke it autonomously.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import raw helper functions from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    list_years_for_company,
    get_quarterly_net_revenues,
    calculate_annual_net_revenue,
    get_variance_breakdown,
    list_variance_categories,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @_make_tool so the agent can call it
# ---------------------------------------------------------------------------

@_make_tool
def list_available_companies_tool() -> List[str]:
    """Return all company names present in the finance database.

    Returns:
        List[str]: Alphabetically sorted company names.
    """

    return list_available_companies()


@_make_tool
def list_years_for_company_tool(company_name: str) -> List[int]:
    """List every fiscal year for which quarterly revenue data exist.

    Args:
        company_name: Exact company name (e.g., "Entergy Texas, Inc.").

    Returns:
        Sorted list of fiscal years (e.g., [2007, 2008]).
    """

    return list_years_for_company(company_name)


@_make_tool
def get_quarterly_net_revenues_tool(company_name: str, year: int) -> List[float]:
    """Fetch the quarterly net-revenue figures for a given company and year.

    Args:
        company_name: Company whose data to retrieve.
        year: Fiscal year (e.g., 2008).

    Returns:
        Net-revenue values for Q1→Q4 (in millions of USD).
    """

    return get_quarterly_net_revenues(company_name, year)


@_make_tool
def calculate_annual_net_revenue_tool(company_name: str, year: int) -> float:
    """Return the total *annual* net revenue for the specified company & year.

    Args:
        company_name: Company name.
        year: Fiscal year.

    Returns:
        Annual net revenue (in millions of USD, one-decimal precision).
    """

    return calculate_annual_net_revenue(company_name, year)


# ---------------------------------------------------------------------------
# Additional (non-essential) tools – included for completeness / decoys
# ---------------------------------------------------------------------------

@_make_tool
def get_variance_breakdown_tool(company_name: str, year: int) -> List[Tuple[str, float]]:
    """Provide (category, amount) pairs explaining revenue variance.

    Args:
        company_name: Company name.
        year: Fiscal year whose variance data to retrieve.

    Returns:
        List of tuples where each tuple contains (category, amount_in_millions).
    """

    return get_variance_breakdown(company_name, year)


@_make_tool
def list_variance_categories_tool(company_name: str, year: int) -> List[str]:
    """List only the variance-category names recorded for a given year.

    Args:
        company_name: Company name.
        year: Fiscal year.

    Returns:
        Variance category names.
    """

    return list_variance_categories(company_name, year)


# ---------------------------------------------------------------------------
# Public export – the exact list that agent_runner.py imports and uses
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_companies_tool,
    list_years_for_company_tool,
    get_quarterly_net_revenues_tool,
    calculate_annual_net_revenue_tool,
    get_variance_breakdown_tool,
    list_variance_categories_tool,
]
