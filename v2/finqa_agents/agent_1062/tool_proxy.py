from __future__ import annotations

"""Tool proxy that exposes the *exact* same callable surfaces defined in
`tools_augmented.py`, but wrapped with the `@smolagents.tools.tool` decorator
so that HuggingFace *smolagents* can discover and invoke them.

The list `TOOLS` is what `agent_runner.py` imports and feeds to the
`ToolCallingAgent` builder.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic helpers (NOT decorated)                         
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    fetch_balance_sheet_line_item,
    compute_total_debt,
    compute_liquid_assets,
    calculate_ratio,
    # supplementary / decoy helpers
    fetch_income_statement_line_item,
    compute_sum,
)

# ---------------------------------------------------------------------------
# 🔧  WRAPPED VERSIONS THAT THE LLM CAN CALL                                
# ---------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return every company name contained in the synthetic finance database.

    Args:
    Returns:
        A list of company names as strings.
    """

    return list_companies()


@_make_tool
def fetch_balance_sheet_line_item_tool(company: str, year: int, metric_key: str) -> float:
    """Fetch a single balance-sheet figure (in millions of USD).

    Args:
        company: Exact company name (e.g. "3M").
        year: Fiscal year (e.g. 2007).
        metric_key: Balance-sheet metric identifier such as
            ``short_term_debt``, ``long_term_debt``, ``cash_equivalents`` or
            ``marketable_securities``.

    Returns:
        The requested metric value expressed in millions of USD.
    """

    return fetch_balance_sheet_line_item(company, year, metric_key)


@_make_tool
def compute_total_debt_tool(short_term_debt: float, long_term_debt: float) -> float:
    """Combine short-term and long-term debt to obtain TOTAL debt (millions USD).

    Args:
        short_term_debt: Short-term debt in millions of USD.
        long_term_debt: Long-term debt in millions of USD.

    Returns:
        Total debt (short_term_debt + long_term_debt) in millions of USD.
    """

    return compute_total_debt(short_term_debt, long_term_debt)


@_make_tool
def compute_liquid_assets_tool(cash_equivalents: float, marketable_securities: float) -> float:
    """Combine cash equivalents and marketable securities to obtain liquid assets.

    Args:
        cash_equivalents: Cash & cash equivalents in millions of USD.
        marketable_securities: Marketable securities in millions of USD.

    Returns:
        Total liquid assets in millions of USD.
    """

    return compute_liquid_assets(cash_equivalents, marketable_securities)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, decimal_places: int = 2) -> float:
    """Return ``numerator / denominator`` rounded to *decimal_places* decimals.

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio.
        decimal_places: Digits to round to (default = 2).

    Returns:
        Rounded ratio as a float.
    """

    return calculate_ratio(numerator, denominator, decimal_places)


# --------------------- supplementary / distraction tools -------------------


@_make_tool
def fetch_income_statement_line_item_tool(company: str, year: int, metric_key: str) -> Optional[float]:
    """Fetch a value from the income statement, if present.  (Decoy tool.)

    Args:
        company: Exact company name.
        year: Fiscal year.
        metric_key: Income-statement metric identifier.

    Returns:
        The requested metric value or ``None`` if it is not found.
    """

    return fetch_income_statement_line_item(company, year, metric_key)


@_make_tool
def compute_sum_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers. (Utility / decoy).

    Args:
        values: List of numeric values.

    Returns:
        Sum of the supplied values.
    """

    return compute_sum(values)


# ---------------------------------------------------------------------------
# Registry consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_companies_tool,
    fetch_balance_sheet_line_item_tool,
    compute_total_debt_tool,
    compute_liquid_assets_tool,
    calculate_ratio_tool,
    fetch_income_statement_line_item_tool,
    compute_sum_tool,
]
