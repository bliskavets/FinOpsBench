from __future__ import annotations

"""tool_proxy.py
This module exposes the *domain* helpers implemented in ``tools_augmented.py``
as SmolAgents-compatible tools so that an end-user can plug them into a
``ToolCallingAgent`` (see ``agent_runner.py``).

Every public helper in ``tools_augmented.py`` receives a thin wrapper that:
1. Adds the ``@_make_tool`` decorator expected by *smolagents*;
2. Provides a Google-style docstring with explicit Args / Returns sections;
3. Forwards the call to the real helper implementation.

The wrapped callables are then collected in the ``TOOLS`` list which is
imported by ``agent_runner.py``.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    get_company_id,
    list_filings_for_company,
    get_requested_retail_rate_increase_dollars,
    get_net_revenue_increase_dollars,
    dollars_to_millions,
    get_operating_margin,
    list_metrics_for_filing,
    get_metric_amount_dollars,
)

###############################################################################
# Core tools that are useful for solving the target task                     #
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name stored in the database.

    Args:
    Returns:
        A list of company names present in the SQLite database.
    """
    return list_companies()


@_make_tool
def list_filings_for_company_tool(company_name: str) -> List[int]:
    """Return all filing years on record for a given company.

    Args:
        company_name: Company name (case-insensitive).

    Returns:
        A list of filing years (integers) for *company_name* sorted ascending.
    """
    return list_filings_for_company(company_name)


@_make_tool
def get_requested_retail_rate_increase_dollars_tool(company: str, year: int) -> Optional[float]:
    """Fetch the requested retail rate increase for the specified filing.

    Args:
        company: Company name (case-insensitive).
        year:    Filing year.

    Returns:
        Requested retail rate increase expressed in **raw US dollars**, or
        ``None`` if the metric is missing.
    """
    return get_requested_retail_rate_increase_dollars(company, year)


@_make_tool
def get_net_revenue_increase_dollars_tool(company: str, year: int) -> Optional[float]:
    """Fetch the net revenue increase for the specified filing.

    Args:
        company: Company name (case-insensitive).
        year:    Filing year.

    Returns:
        Net revenue increase expressed in **raw US dollars**, or ``None`` if
        the metric is missing.
    """
    return get_net_revenue_increase_dollars(company, year)


@_make_tool
def dollars_to_millions_tool(amount_dollars: float) -> float:
    """Convert a dollar amount into millions of dollars.

    Args:
        amount_dollars: Amount in **raw** US dollars.

    Returns:
        The same monetary value expressed in **millions** of dollars.
    """
    return dollars_to_millions(amount_dollars)

###############################################################################
# Supplementary / distraction tools – not strictly required for the answer   #
###############################################################################


@_make_tool
def get_operating_margin_tool(company: str, year: int) -> Optional[float]:
    """Return the operating margin (0-1) for a given filing.

    Args:
        company: Company name (case-insensitive).
        year:    Filing year.

    Returns:
        Operating margin as a float between 0 and 1, or ``None`` if missing.
    """
    return get_operating_margin(company, year)


@_make_tool
def list_metrics_for_filing_tool(company: str, year: int) -> List[str]:
    """List every metric stored for a particular company/year filing.

    Args:
        company: Company name (case-insensitive).
        year:    Filing year.

    Returns:
        A list of metric names available for the specified filing.
    """
    return list_metrics_for_filing(company, year)


@_make_tool
def get_metric_amount_dollars_tool(company: str, year: int, metric_name: str) -> Optional[float]:
    """Generic accessor that retrieves *any* metric amount in dollars.

    Args:
        company:     Company name (case-insensitive).
        year:        Filing year.
        metric_name: Metric name exactly as stored in the DB.

    Returns:
        The metric value in **raw US dollars**, or ``None`` if absent.
    """
    return get_metric_amount_dollars(company, year, metric_name)

###############################################################################
# Optional helper – sometimes useful but rarely needed                       #
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal database ID for the specified company.

    Args:
        company_name: Company name (case-insensitive).

    Returns:
        The internal integer ID, or ``None`` if the company does not exist.
    """
    return get_company_id(company_name)

###############################################################################
# The list imported by ``agent_runner.py``                                   #
###############################################################################

TOOLS = [
    # Core tools
    list_companies_tool,
    list_filings_for_company_tool,
    get_requested_retail_rate_increase_dollars_tool,
    get_net_revenue_increase_dollars_tool,
    dollars_to_millions_tool,
    # Supplementary / distraction tools
    get_operating_margin_tool,
    list_metrics_for_filing_tool,
    get_metric_amount_dollars_tool,
    # Helper
    get_company_id_tool,
]