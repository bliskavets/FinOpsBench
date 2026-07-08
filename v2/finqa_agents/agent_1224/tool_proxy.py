from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible tool wrappers around the helper functions in
``tools_augmented.py``.  Each wrapper **must** document every parameter so that
`smolagents` can auto-generate the JSON schema used for tool calling.
"""
from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    filter_companies_by_substring,
    get_quarterly_dividends,
    compute_annual_dividend,
    compute_percentage_increase,
    get_stock_price_on_date,
    get_average_close_price,
)

###############################################################################
# Primary (signal-path) tools                                                 #
###############################################################################

@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the finance database.

    Returns:
        List[str]: Alphabetically-sorted company names.
    """
    return list_companies()


@_make_tool
def filter_companies_by_substring_tool(substr: str) -> List[str]:
    """Find company names that contain a given substring.

    Args:
        substr (str): Case-insensitive substring to look for, e.g. ``"delphi"``.

    Returns:
        List[str]: Matching company names.
    """
    return filter_companies_by_substring(substr)


@_make_tool
def get_quarterly_dividends_tool(company_name: str, fiscal_year: int) -> List[float]:
    """Retrieve the four quarterly dividend amounts for a company & fiscal year.

    Args:
        company_name (str): Exact company name as stored in the DB.
        fiscal_year  (int): Fiscal year of interest (e.g., ``2016``).

    Returns:
        List[float]: Four dividend values (USD per share) for Q1-Q4.
    """
    return get_quarterly_dividends(company_name, fiscal_year)


@_make_tool
def compute_annual_dividend_tool(quarterly_amounts: List[float]) -> float:
    """Aggregate four quarterly dividends into a single annual figure.

    Args:
        quarterly_amounts (List[float]): Exactly four quarterly dividend values.

    Returns:
        float: Total dividend per share for the fiscal year (USD).
    """
    return compute_annual_dividend(quarterly_amounts)


@_make_tool
def compute_percentage_increase_tool(old_value: float, new_value: float) -> int:
    """Compute the percentage increase from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline numeric value.
        new_value (float): New numeric value to compare against *old_value*.

    Returns:
        int: Percentage increase (rounded to the nearest integer).
    """
    return compute_percentage_increase(old_value, new_value)

###############################################################################
# Supplementary / distraction tools                                          #
###############################################################################

@_make_tool
def get_stock_price_on_date_tool(company_name: str, iso_date: str) -> float:
    """Return a company's closing share price on a specific ISO date.

    Args:
        company_name (str): Exact company name.
        iso_date (str): Date in ``YYYY-MM-DD`` format.

    Returns:
        float: Closing price in USD.
    """
    return get_stock_price_on_date(company_name, iso_date)


@_make_tool
def get_average_close_price_tool(company_name: str, year: int) -> float:
    """Compute the average daily close price for a company over a calendar year.

    Args:
        company_name (str): Exact company name.
        year (int): Calendar year (e.g., ``2016``).

    Returns:
        float: Average close price rounded to four decimals.
    """
    return get_average_close_price(company_name, year)

###############################################################################
# Public list of tool objects                                                #
###############################################################################

TOOLS = [
    list_companies_tool,
    filter_companies_by_substring_tool,
    get_quarterly_dividends_tool,
    compute_annual_dividend_tool,
    compute_percentage_increase_tool,
    # Distraction tools (not required for the optimal answer)
    get_stock_price_on_date_tool,
    get_average_close_price_tool,
]