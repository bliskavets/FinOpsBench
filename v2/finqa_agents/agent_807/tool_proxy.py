from __future__ import annotations

"""tool_proxy.py – Adapts the raw functions in *tools_augmented.py* into
smolagents-compatible Tool objects so that *agent_runner.py* can import and use
them.  The wrappers do **not** add any new logic – they simply expose the
original helpers through the @_make_tool decorator.
"""

from typing import Dict, List

from tools_augmented import (
    list_repurchase_quarters,
    get_quarterly_repurchase_shares_thousand,
    get_quarterly_repurchase_cost_thousand,
    get_summary_repurchase_data,
    get_dividend_per_share,
)

# ---------------------------------------------------------------------------
# smolagents tooling
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool


# ---------------------------------------------------------------------------
# Thin wrappers around the underlying domain helpers
# ---------------------------------------------------------------------------

@_make_tool
def list_repurchase_quarters_tool(year: int) -> List[str]:
    """Return the fiscal-quarter labels that contain repurchase data for *year*.

    Args:
        year: Fiscal year (e.g., 2019).
    Returns:
        List of quarters such as ["Q1", "Q2", ...].
    """
    return list_repurchase_quarters(year)


@_make_tool
def get_quarterly_repurchase_shares_thousand_tool(year: int, quarter: str) -> float:
    """Thousands of shares repurchased in *year*-*quarter*.

    Args:
        year: Fiscal year (e.g., 2019).
        quarter: Fiscal quarter label ("Q1", "Q2", etc.).
    Returns:
        Shares repurchased, expressed in *thousands* of shares.
    """
    return get_quarterly_repurchase_shares_thousand(year, quarter)


@_make_tool
def get_quarterly_repurchase_cost_thousand_tool(year: int, quarter: str) -> float:
    """Thousands of U.S. dollars spent on repurchases in *year*-*quarter*.

    Args:
        year: Fiscal year (e.g., 2019).
        quarter: Fiscal quarter label ("Q1", "Q2", etc.).
    Returns:
        Repurchase cash outlay in *thousands* of USD.
    """
    return get_quarterly_repurchase_cost_thousand(year, quarter)


@_make_tool
def get_summary_repurchase_data_tool(year: int) -> Dict[str, float]:
    """Return year-level repurchase summary figures (shares & cost).

    Args:
        year: Fiscal year (e.g., 2019).
    Returns:
        Dictionary with keys ``shares_million`` and ``cost_million``.
    """
    return get_summary_repurchase_data(year)


@_make_tool
def get_dividend_per_share_tool(year: int, quarter: str) -> float:
    """Return the cash dividend per share declared for *year*-*quarter*.

    Args:
        year: Fiscal year (e.g., 2019).
        quarter: Fiscal quarter label ("Q1", "Q2", etc.).
    Returns:
        Dividend per share in USD.
    """
    return get_dividend_per_share(year, quarter)


# ---------------------------------------------------------------------------
# Public list of Tool objects to be imported by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_repurchase_quarters_tool,
    get_quarterly_repurchase_shares_thousand_tool,
    get_quarterly_repurchase_cost_thousand_tool,
    get_summary_repurchase_data_tool,
    get_dividend_per_share_tool,
]
