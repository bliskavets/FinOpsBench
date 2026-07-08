from __future__ import annotations

"""tool_proxy.py – exposes the augmented finance-domain helper functions as
smolagents-compatible tools so that *agent_runner.py* can import and use them.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_companies,
    list_fiscal_years,
    list_cash_flow_categories_for_company,
    get_cash_flow_amount,
    get_operating_cash_flow,
    compute_absolute_percentage_change,
)

###############################################################################
# Wrappers – each turns a plain Python function into a smolagents Tool object
###############################################################################


@_make_tool
def search_companies_tool(keyword: str) -> List[Tuple[str, str]]:
    """Search for companies whose ticker *or* name contains ``keyword``.

    Args:
        keyword: Free-text query (case-insensitive).
    Returns:
        Alphabetically sorted list of ``(ticker, full_name)`` tuples.
    """
    return search_companies(keyword)


@_make_tool
def list_fiscal_years_tool(ticker: str) -> List[int]:
    """List the fiscal years for which any cash-flow data exist for *ticker*.

    Args:
        ticker: Company stock-ticker symbol.
    Returns:
        Sorted list of integer fiscal years, e.g. ``[2008, 2009, 2010]``.
    """
    return list_fiscal_years(ticker)


@_make_tool
def list_cash_flow_categories_for_company_tool(ticker: str) -> List[str]:
    """Return all distinct cash-flow line-item names stored for *ticker*.

    Args:
        ticker: Company ticker symbol.
    Returns:
        Alphabetically sorted list of canonical category names (lower-case).
    """
    return list_cash_flow_categories_for_company(ticker)


@_make_tool
def get_cash_flow_amount_tool(ticker: str, fiscal_year: int, category_name: str) -> int:
    """Fetch the signed cash-flow amount (USD thousands) for the given inputs.

    Args:
        ticker: Company ticker symbol.
        fiscal_year: Fiscal year (e.g. ``2010``).
        category_name: Exact cash-flow line-item name.
    Returns:
        Signed integer – positive for inflows, negative for outflows.
    """
    return get_cash_flow_amount(ticker, fiscal_year, category_name)


@_make_tool
def get_operating_cash_flow_tool(ticker: str, fiscal_year: int) -> int:
    """Convenience wrapper returning the operating cash-flow figure.

    It internally fetches the category ``"net cash provided by operating activities"``.

    Args:
        ticker: Company ticker symbol.
        fiscal_year: Fiscal year.
    Returns:
        Signed integer (thousands of USD).
    """
    return get_operating_cash_flow(ticker, fiscal_year)


@_make_tool
def compute_absolute_percentage_change_tool(new_value: int, old_value: int) -> float:
    """Compute ``(|new_value| − |old_value|) / |old_value| × 100``.

    Args:
        new_value: New signed value.
        old_value: Old signed value.
    Returns:
        Percentage change as a Python ``float``.
    """
    return compute_absolute_percentage_change(new_value, old_value)


###############################################################################
# Public list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    search_companies_tool,
    list_fiscal_years_tool,
    list_cash_flow_categories_for_company_tool,
    get_cash_flow_amount_tool,
    get_operating_cash_flow_tool,  # included even though it is a distraction
    compute_absolute_percentage_change_tool,
]
