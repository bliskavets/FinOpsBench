from __future__ import annotations

"""Tool-proxy layer that exposes the augmented financial-analysis helpers
as *smolagents*-compatible Tool objects.

The agent_runner.py script simply does:
    from tool_proxy import TOOLS
and expects TOOLS to be a **list of smolagents.Tool objects** ready to be fed
into a ToolCallingAgent.

We therefore import the raw domain functions defined in *tools_augmented.py*,
wrap each one with the ``@tool`` decorator supplied by *smolagents*, and then
export them in the TOOLS list.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_gaap_cash_from_operations,
    list_securitization_quarters,
    get_quarterly_securitization_amount,
    get_total_securitization_amount,
    compute_adjusted_cash_from_operations,
    compute_percentage,
    get_dividends_paid,
    get_capex,
    list_all_metrics,
)

###############################################################################
# Core data-access & math helpers                                             #
###############################################################################


@_make_tool
def get_gaap_cash_from_operations_tool(year: int) -> float:  # noqa: D401
    """Return GAAP cash provided by operating activities for *year* (in M$).

    Args:
        year: Fiscal year (e.g., 2010).

    Returns:
        GAAP cash from operations, in millions of USD.
    """
    return get_gaap_cash_from_operations(year)


@_make_tool
def list_securitization_quarters_tool(year: int) -> List[str]:  # noqa: D401
    """List quarters that have receivables-securitization data for *year*.

    Args:
        year: Fiscal year.

    Returns:
        List such as ["Q1", "Q2", "Q3", "Q4"].
    """
    return list_securitization_quarters(year)


@_make_tool
def get_quarterly_securitization_amount_tool(year: int, quarter: str) -> float:  # noqa: D401
    """Return securitization-facility amount drawn in *quarter* of *year*.

    Args:
        year: Fiscal year (e.g., 2010).
        quarter: Quarter label ("Q1" – "Q4", case-insensitive).

    Returns:
        Amount in millions of USD for the specified quarter.
    """
    return get_quarterly_securitization_amount(year, quarter)


@_make_tool
def get_total_securitization_amount_tool(year: int) -> float:  # noqa: D401
    """Return the **annual total** drawn on the securitization facility.

    Args:
        year: Fiscal year.

    Returns:
        Total amount (sum of quarters) in millions of USD.
    """
    return get_total_securitization_amount(year)


@_make_tool
def compute_adjusted_cash_from_operations_tool(year: int) -> float:  # noqa: D401
    """Compute GAAP cash-from-ops **plus** securitization for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Adjusted cash provided by operations, in millions of USD.
    """
    return compute_adjusted_cash_from_operations(year)


@_make_tool
def compute_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:  # noqa: D401
    """Compute *part* as a percentage of *whole* (rounded).

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Number of decimal places to round to (default 1).

    Returns:
        Percentage value rounded to *decimals* places.
    """
    return compute_percentage(part, whole, decimals)

###############################################################################
# Distractor / non-essential helpers                                         #
###############################################################################


@_make_tool
def get_dividends_paid_tool(year: int) -> float:  # noqa: D401
    """Return dividends paid in *year* (noise data).

    Args:
        year: Fiscal year.

    Returns:
        Dividends paid (M$) or ``None`` if missing.
    """
    return get_dividends_paid(year)  # type: ignore[return-value]


@_make_tool
def get_capex_tool(year: int) -> float:  # noqa: D401
    """Return capital expenditure (CAPEX) for *year* – distractor information.

    Args:
        year: Fiscal year.

    Returns:
        CAPEX amount in millions of USD or ``None``.
    """
    return get_capex(year)  # type: ignore[return-value]


@_make_tool
def list_all_metrics_tool(year: int) -> List[str]:  # noqa: D401
    """List miscellaneous metric names stored for *year* (pure noise).

    Args:
        year: Fiscal year.

    Returns:
        List of metric identifiers found in the *miscellany_metrics* table.
    """
    return list_all_metrics(year)


# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py                                   
# ---------------------------------------------------------------------------

TOOLS = [
    # Core helpers
    get_gaap_cash_from_operations_tool,
    list_securitization_quarters_tool,
    get_quarterly_securitization_amount_tool,
    get_total_securitization_amount_tool,
    compute_adjusted_cash_from_operations_tool,
    compute_percentage_tool,
    # Distractors
    get_dividends_paid_tool,
    get_capex_tool,
    list_all_metrics_tool,
]