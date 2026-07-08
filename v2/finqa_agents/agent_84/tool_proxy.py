from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the same database-helper functions as *tools_augmented.py* but wrapped
with the `@tool` decorator expected by HuggingFace's *smolagents* library.  The
`agent_runner.py` script simply imports `TOOLS` from here and passes that list
into the `ToolCallingAgent` constructor – nothing else is required.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* business-logic helpers that actually talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_sales_local,
    convert_to_usd,
    get_company_sales_usd,
    list_all_companies,
    get_company_segments,
    get_total_sales_usd_for_year,
)

# ---------------------------------------------------------------------------
# Public, LLM-callable wrappers (Google-style docstrings for smolagents)
# ---------------------------------------------------------------------------


@_make_tool
def get_company_sales_local_tool(company_name: str, year: int) -> Dict[str, Any]:
    """Return the sales figure originally reported by a company.

    Args:
        company_name: Exact company name (case-insensitive).
        year: Fiscal year (e.g. 2014).

    Returns:
        Dict with keys:
            amount – numeric value as reported (float).
            currency – 3-letter ISO currency code (str).
    """

    return get_company_sales_local(company_name, year)


@_make_tool
def convert_to_usd_tool(amount: float, currency_code: str, year: int) -> float:
    """Convert a monetary amount to U.S. dollars.

    Args:
        amount: The monetary value expressed in `currency_code` units.
        currency_code: 3-letter ISO currency code (e.g. "EUR").
        year: Fiscal year that corresponds to the amount.

    Returns:
        Equivalent amount in USD (float).
    """

    return convert_to_usd(amount, currency_code, year)


@_make_tool
def get_company_sales_usd_tool(company_name: str, year: int) -> float:
    """Return a company's sales already converted to USD for a given year.

    Args:
        company_name: Exact company name.
        year: Fiscal year (e.g. 2014).

    Returns:
        Sales amount in USD (float).
    """

    return get_company_sales_usd(company_name, year)


@_make_tool
def list_all_companies_tool() -> List[str]:
    """List every company present in the synthetic finance database.

    Returns:
        Alphabetically sorted list of company names.
    """

    return list_all_companies()


@_make_tool
def get_company_segments_tool(company_name: str) -> List[str]:
    """Retrieve the business segments associated with a company.

    Args:
        company_name: Exact company name.

    Returns:
        List of segment names (may be empty).
    """

    return get_company_segments(company_name)


@_make_tool
def get_total_sales_usd_for_year_tool(year: int) -> float:
    """Return aggregate USD-denominated sales for all companies in a year.

    Args:
        year: Fiscal year (e.g. 2014).

    Returns:
        Total sales expressed in USD (float).
    """

    return get_total_sales_usd_for_year(year)


# ---------------------------------------------------------------------------
# List of tool callables consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_company_sales_local_tool,
    convert_to_usd_tool,
    get_company_sales_usd_tool,
    list_all_companies_tool,
    get_company_segments_tool,
    get_total_sales_usd_for_year_tool,
]
