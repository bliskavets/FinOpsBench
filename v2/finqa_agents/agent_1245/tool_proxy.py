from __future__ import annotations

"""
Proxy module that exposes the *tools* from tools_augmented.py in a format
understandable by HuggingFace's *smolagents* library.  Each helper function is
wrapped with the `@_make_tool` decorator which converts it into a `Tool`
object.  The list `TOOLS` is what `agent_runner.py` imports and passes to the
agent.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # decorator → Tool object

from tools_augmented import (
    list_companies,
    list_fiscal_years,
    list_timeframes,
    list_available_categories,
    get_amount,
    get_average_amount_across_years,  # decoy – still exposed
)

###############################################################################
# Wrapper functions – every one becomes an invocable Tool for the LLM agent
###############################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return a sorted list of all company names contained in the database."""

    return list_companies()


@_make_tool
def list_fiscal_years_tool(company: str) -> List[int]:
    """Return the fiscal years that have data for the given company.

    Args:
        company: Company name (case-insensitive).
    Returns:
        Sorted list of fiscal years with contractual-obligation data.
    """

    return list_fiscal_years(company)


@_make_tool
def list_timeframes_tool() -> List[str]:
    """Return all canonical timeframe codes that can be queried."""

    return list_timeframes()


@_make_tool
def list_available_categories_tool(company: str, fiscal_year: int) -> List[str]:
    """Return obligation categories present for *(company, fiscal_year)*.

    Args:
        company: Company name.
        fiscal_year: Four-digit fiscal year, e.g. 2002.
    Returns:
        Alphabetically sorted list of obligation categories.
    """

    return list_available_categories(company, fiscal_year)


@_make_tool
def get_amount_tool(
    company: str,
    fiscal_year: int,
    category: str,
    timeframe: str,
) -> Optional[float]:
    """Return the stored monetary amount for the specified 4-tuple.

    Args:
        company: Company name.
        fiscal_year: Four-digit fiscal year (e.g., 2002).
        category: Obligation category (exact text).
        timeframe: Timeframe code such as "total" or "less_than_1_year".
    Returns:
        Amount as float or ``None`` if the combination is not present.
    """

    return get_amount(company, fiscal_year, category, timeframe)


# ---------------------------------------------------------------------------
# Decoy helper – not needed for the optimal reasoning path but exposed anyway
# ---------------------------------------------------------------------------


@_make_tool
def get_average_amount_across_years_tool(
    company: str,
    category: str,
    timeframe: str,
) -> Optional[float]:
    """Return the *average* amount across *all* fiscal years (decoy).

    Args:
        company: Company name.
        category: Obligation category.
        timeframe: Timeframe code.
    Returns:
        Average amount across every fiscal year, or ``None`` if data are missing.
    """

    return get_average_amount_across_years(company, category, timeframe)


###############################################################################
# Public export – list of Tool objects consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_companies_tool,
    list_fiscal_years_tool,
    list_timeframes_tool,
    list_available_categories_tool,
    get_amount_tool,
    get_average_amount_across_years_tool,  # decoy
]
