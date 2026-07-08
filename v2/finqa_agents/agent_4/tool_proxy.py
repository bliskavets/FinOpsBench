from __future__ import annotations

"""tool_proxy.py – expose the domain helpers contained in *tools_augmented.py*
through HuggingFace *smolagents* so that they can be called by the LLM agent
constructed in *agent_runner.py*.

Every helper is wrapped with the `@smolagents.tools.tool` decorator which
creates a `Tool` object whose JSON schema is inferred from the function
signature & docstring.  All wrapped tools are gathered into the public
``TOOLS`` list that *agent_runner.py* expects to import.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_companies,
    list_metrics_for_company,
    list_available_years,
    get_metric_value,
    compute_percentage_change,
    get_operating_income,  # decoy
    get_gross_revenue,     # decoy
)

###############################################################################
# Primary helpers – required for the optimal reasoning chain                  #
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Return company names whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to match against company names (case-insensitive).

    Returns:
        A list of matching company names sorted alphabetically.
    """
    return search_companies(keyword)


@_make_tool
def list_metrics_for_company_tool(company_name: str) -> List[str]:
    """List all metric *codes* tracked for the specified company.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        A list of metric codes (e.g. ["NET_REV", "OPER_INC" …]).
    """
    return list_metrics_for_company(company_name)


@_make_tool
def list_available_years_tool(company_name: str, metric_code: str) -> List[int]:
    """Return the years for which *metric_code* exists for *company_name*.

    Args:
        company_name: Exact company name.
        metric_code: Financial metric code (e.g. "NET_REV").

    Returns:
        A sorted list of integer years.
    """
    return list_available_years(company_name, metric_code)


@_make_tool
def get_metric_value_tool(company_name: str, year: int, metric_code: str) -> float:
    """Get the numeric value for a company / year / metric triple.

    Args:
        company_name: Exact company name.
        year: Fiscal year (e.g. 2008).
        metric_code: Financial metric code (e.g. "NET_REV").

    Returns:
        The metric amount expressed in millions of USD.
    """
    return get_metric_value(company_name, year, metric_code)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, decimals: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value.
        decimals: Number of decimal places to include in the formatted result.

    Returns:
        A formatted percentage string (e.g. "-3.2%").
    """
    return compute_percentage_change(old_value, new_value, decimals)

###############################################################################
# Decoy helpers – present but *not* required for the optimal plan             #
###############################################################################


@_make_tool
def get_operating_income_tool(company_name: str, year: int) -> float:
    """Return operating income (decoy helper).

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        Operating income in millions of USD.
    """
    return get_operating_income(company_name, year)


@_make_tool
def get_gross_revenue_tool(company_name: str, year: int) -> float:
    """Return gross revenue (decoy helper).

    Args:
        company_name: Exact company name.
        year: Fiscal year.

    Returns:
        Gross revenue in millions of USD.
    """
    return get_gross_revenue(company_name, year)

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    search_companies_tool,
    list_metrics_for_company_tool,
    list_available_years_tool,
    get_metric_value_tool,
    compute_percentage_change_tool,
    get_operating_income_tool,  # decoy
    get_gross_revenue_tool,     # decoy
]

__all__ = ["TOOLS"]