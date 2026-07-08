from __future__ import annotations

"""tool_proxy.py

This module exposes the *TOOLS* list consumed by ``agent_runner.py``.
Each element of the list is a wrapper around a business-logic helper from
``tools_augmented.py`` and is decorated with ``@smolagents.tools.tool`` so
that the HuggingFace *smolagents* runtime can discover and invoke it.

Important: *smolagents* inspects the docstring of every tool in order to build
an OpenAI-compatible JSON schema.  Therefore **every argument must be
explicitly documented** under an ``Args:`` section, otherwise schema
generation will fail.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    list_company_segments,
    get_segment_revenue,
    sum_company_revenue,
    calculate_percentage_change,
    format_percent_round,
    get_company_acquisition_history,  # distractor
    get_average_fx_rate,  # distractor
)

###############################################################################
# Core analytical tools
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names present in the database.

    Args:
    Returns:
        List[str]: Alphabetically-sorted list with every company name.
    """

    return list_companies()


@_make_tool
def list_company_segments_tool(company_name: str) -> List[str]:
    """List the business segments that belong to a company.

    Args:
        company_name: Exact company name (e.g., "Aon").
    Returns:
        List[str]: Segment names associated with the company.
    """

    return list_company_segments(company_name)


@_make_tool
def get_segment_revenue_tool(company_name: str, segment_name: str, year: int) -> float:
    """Retrieve segment-level revenue (in millions USD).

    Args:
        company_name: Target company (e.g., "Aon").
        segment_name: Business segment name (e.g., "HR Solutions").
        year: Fiscal year (e.g., 2011).
    Returns:
        Revenue expressed in millions of USD for the specified segment & year.
    """

    return get_segment_revenue(company_name, segment_name, year)


@_make_tool
def sum_company_revenue_tool(company_name: str, year: int) -> float:
    """Aggregate revenue across *all* segments for a company in a year.

    Args:
        company_name: Company for which to sum segment revenues.
        year: Fiscal year (e.g., 2011).
    Returns:
        float: Total consolidated revenue in millions of USD for that year.
    """

    return sum_company_revenue(company_name, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer / ending value.
        old_value: The baseline / starting value.
    Returns:
        float: Percentage change, positive for an increase, negative for a decrease.
    """

    return calculate_percentage_change(new_value, old_value)


@_make_tool
def format_percent_round_tool(value: float) -> str:
    """Round a numeric percentage to the nearest whole number and append "%".

    Args:
        value: Numeric percentage (e.g., 113.4).
    Returns:
        str: Percentage string rounded to the nearest integer with a trailing "%" (e.g., "113%").
    """

    return format_percent_round(value)

###############################################################################
# Supplementary / distractor tools – not required for the optimal plan
###############################################################################


@_make_tool
def get_company_acquisition_history_tool(company_name: str) -> List[Dict[str, Any]]:
    """Return acquisition events for *company_name*.

    Args:
        company_name: Company whose acquisitions should be listed.
    Returns:
        List[Dict[str, Any]]: Each dict contains keys ``acquiree``, ``acq_date`` and ``price_musd``.
    """

    return get_company_acquisition_history(company_name)


@_make_tool
def get_average_fx_rate_tool(currency_code: str, start_date: str, end_date: str) -> float:
    """Return the average USD exchange rate for a currency in a date range.

    Args:
        currency_code: ISO currency code (e.g., "EUR").
        start_date: Inclusive start date in ISO format (YYYY-MM-DD).
        end_date: Inclusive end date in ISO format (YYYY-MM-DD).
    Returns:
        float: Average USD exchange rate during the specified period.
    """

    return get_average_fx_rate(currency_code, start_date, end_date)

###############################################################################
# Consolidated list of tools exposed to *agent_runner.py*
###############################################################################

TOOLS = [
    list_companies_tool,
    list_company_segments_tool,
    get_segment_revenue_tool,
    sum_company_revenue_tool,
    calculate_percentage_change_tool,
    format_percent_round_tool,
    get_company_acquisition_history_tool,
    get_average_fx_rate_tool,
]
