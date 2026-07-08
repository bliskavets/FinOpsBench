from __future__ import annotations

"""tool_proxy.py

This module exposes the **exact** set of callable tools that the grading script
(agent_runner.py) expects.  Every primitive comes from *tools_augmented.py* and
is wrapped with the `@smolagents.tools.tool` decorator so that the smol-agents
runtime can inspect the signature / docstring and auto-generate the JSON
schema required for function-calling LLMs.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    get_quarterly_money_pool_amount,
    get_total_money_pool_amount_for_year,
    compute_percent_change,
    get_cash_flow_transactions,
    sum_cash_flow_for_year,
)

# ---------------------------------------------------------------------------
# Wrap each helper with the smol-agents decorator so they become Tool objects
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years for which money-pool information is available.

    Returns:
        A list of 4-digit years in ascending order.
    """

    return list_available_years()


@_make_tool
def get_quarterly_money_pool_amount_tool(year: int, quarter: int) -> float:
    """Retrieve the receivable/(payable) amount for a single *quarter*.

    Args:
        year: Fiscal year (e.g., 2002).
        quarter: Quarter number (1–4).

    Returns:
        Signed amount in *thousands* of USD (positive = receivable).
    """

    return get_quarterly_money_pool_amount(year, quarter)


@_make_tool
def get_total_money_pool_amount_for_year_tool(year: int) -> float:
    """Return the *annual* receivable/(payable) amount for the given year.

    Args:
        year: Fiscal year, e.g., 2002.

    Returns:
        Signed annual amount (thousands of USD).
    """

    return get_total_money_pool_amount_for_year(year)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float) -> float:
    """Compute `((new − old) / |old|) × 100`.

    Args:
        old_value: Baseline value.
        new_value: Comparison value.

    Returns:
        Percentage change (float).  If *old_value* is 0, returns +∞.
    """

    return compute_percent_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal answer
# ---------------------------------------------------------------------------


@_make_tool
def get_cash_flow_transactions_tool(start_date: str, end_date: str, limit: int = 20) -> List[Tuple[str, float, str]]:
    """Fetch up to *limit* random cash-flow transactions in the date range.

    Args:
        start_date: Inclusive start ISO date (YYYY-MM-DD).
        end_date: Inclusive end ISO date (YYYY-MM-DD).
        limit: Maximum number of rows to return (default 20).

    Returns:
        List of tuples ``(tx_date, amount, description)``.
    """

    return get_cash_flow_transactions(start_date, end_date, limit)


@_make_tool
def sum_cash_flow_for_year_tool(year: int) -> float:
    """Sum all cash-flow transactions recorded in the specified calendar year.

    Args:
        year: Calendar year (e.g., 2004).

    Returns:
        Net cash-flow amount in USD.
    """

    return sum_cash_flow_for_year(year)


# ---------------------------------------------------------------------------
# Public export – the grading script imports `TOOLS` directly.
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    get_quarterly_money_pool_amount_tool,
    get_total_money_pool_amount_for_year_tool,
    compute_percent_change_tool,
    get_cash_flow_transactions_tool,  # noise
    sum_cash_flow_for_year_tool,      # noise
]
