from __future__ import annotations

"""
This file exposes a thin *proxy layer* between the raw helper functions in
`tools_augmented.py` and HuggingFace’s *smolagents* runtime used by
`agent_runner.py`.

Each helper is wrapped with `@_make_tool`, which converts a normal Python
function into a *smolagents* `Tool` object whose argument / return-value schema
is auto-inferred from the docstring.  The resulting tool objects are collected
in the `TOOLS` list that `agent_runner.py` imports.
"""

from typing import Any, Dict, List, Optional, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the low-level helper functions that actually hit the SQLite DB or
# perform calculations.  These functions come from the synthetic environment’s
# `tools_augmented.py` module.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_company_ticker,
    list_share_classes,
    get_dividend_policies_for_share_class,
    get_annual_dividend_for_year,
    calculate_quarterly_dividend,
    list_policies_time_range,
    average_annual_dividend,
)

################################################################################
# Wrapper functions – each decorated so *smolagents* can treat them as tools
################################################################################


@_make_tool
def list_companies_tool() -> List[str]:
    """Return all company names stored in the synthetic finance database.

    Returns:
        A list of company names.
    """
    return list_companies()


@_make_tool
def get_company_ticker_tool(company_name: str) -> str:
    """Return the stock-ticker symbol for a company.

    Args:
        company_name: Exact (or case-insensitive) company name.

    Returns:
        The company’s ticker symbol, e.g. "CE" for Celanese.
    """
    return get_company_ticker(company_name)


@_make_tool
def list_share_classes_tool(company_name: str, only_active: bool = False) -> List[str]:
    """List every share class associated with *company_name*.

    Args:
        company_name: Company whose share classes should be listed.
        only_active:  If True, filter out inactive classes.

    Returns:
        A list of share-class names.
    """
    return list_share_classes(company_name, only_active=only_active)


@_make_tool
def get_dividend_policies_for_share_class_tool(
    company_name: str, share_class: str
) -> List[Dict[str, Any]]:
    """Return all dividend-policy records for a given share class.

    Args:
        company_name: Company name.
        share_class:  Share-class name.

    Returns:
        A list of dicts with keys ``start_year``, ``end_year`` and
        ``annual_dividend_millions``.
    """
    return get_dividend_policies_for_share_class(company_name, share_class)


@_make_tool
def get_annual_dividend_for_year_tool(
    company_name: str, share_class: str, year: int
) -> float:
    """Return the *annual* cash dividend (in millions) that applies to *year*.

    Args:
        company_name: Company name.
        share_class:  Share-class name.
        year:         Calendar year.

    Returns:
        Annual dividend in millions of USD.
    """
    return get_annual_dividend_for_year(company_name, share_class, year)


@_make_tool
def calculate_quarterly_dividend_tool(annual_dividend_millions: float) -> float:
    """Convert an annual dividend figure to a per-quarter amount.

    Args:
        annual_dividend_millions: Dividend on an annual basis (millions USD).

    Returns:
        Dividend per quarter (millions USD).
    """
    return calculate_quarterly_dividend(annual_dividend_millions)


# ---------------------------------------------------------------------------
# Auxiliary / distraction tools (included for completeness)
# ---------------------------------------------------------------------------

@_make_tool
def list_policies_time_range_tool(company_name: str, share_class: str) -> List[Tuple[int, int]]:
    """Return only the (start_year, end_year) ranges for dividend policies.

    Args:
        company_name: Company name.
        share_class:  Share-class name.

    Returns:
        A list of tuples like ``(2005, 2007)``.
    """
    return list_policies_time_range(company_name, share_class)


@_make_tool
def average_annual_dividend_tool(company_name: str, share_class: str) -> Optional[float]:
    """Compute the average annual dividend across all policies for a share class.

    Args:
        company_name: Company name.
        share_class:  Share-class name.

    Returns:
        The arithmetic mean of ``annual_dividend_millions``, or ``None`` if no
        policies exist.
    """
    return average_annual_dividend(company_name, share_class)


# ---------------------------------------------------------------------------
# Aggregate all tool objects in the order we want the agent to see them
# ---------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    get_company_ticker_tool,
    list_share_classes_tool,
    get_dividend_policies_for_share_class_tool,
    get_annual_dividend_for_year_tool,
    calculate_quarterly_dividend_tool,
    list_policies_time_range_tool,
    average_annual_dividend_tool,
]
