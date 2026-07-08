from __future__ import annotations

"""Proxy layer that exposes the low-level helpers found in *tools_augmented.py*
via the @_make_tool decorator expected by HuggingFace’s *smolagents* library.

The list named ``TOOLS`` is imported by *agent_runner.py* and therefore must
contain **callable tool objects** (i.e. the decorated wrapper functions).

Each wrapper’s only job is to forward the call to the real implementation while
providing a rich docstring so that *smolagents* can auto-generate JSON schemas
for the tool signatures.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_trust_fund_fair_value,
    get_trust_fund_deposits,
    calculate_trust_fund_difference,
    compute_percent_change,
    format_as_percent,
    list_all_companies,
    get_company_segment,
)

###############################################################################
# Core tools required to solve the task
###############################################################################


@_make_tool
def get_trust_fund_fair_value_tool(company_name: str, year: int) -> float:  # noqa: D401
    """Return the fair value (USD millions) of a company’s decommissioning trust.

    Args:
        company_name: Full legal company name (*case-insensitive*), e.g. "entergy gulf states".
        year: Fiscal year expressed as four digits (e.g. 2001, 2002).

    Returns:
        Fair value of the securities held in the decommissioning trust for
        *company_name* during *year* (USD **millions**).
    """

    return get_trust_fund_fair_value(company_name, year)


@_make_tool
def get_trust_fund_deposits_tool(company_name: str, year: int) -> float:  # noqa: D401
    """Return the deposits plus earnings (USD millions) in a company’s trust fund.

    Args:
        company_name: Full legal company name (*case-insensitive*).
        year: Fiscal year (four digits).

    Returns:
        Deposits *plus* accumulated earnings held in the decommissioning trust
        for the specified company and year (USD **millions**).
    """

    return get_trust_fund_deposits(company_name, year)


@_make_tool
def calculate_trust_fund_difference_tool(fair_value: float, deposits: float) -> float:  # noqa: D401
    """Compute ``fair_value − deposits`` for a decommissioning trust.

    Args:
        fair_value: Fair value of the trust’s securities (USD millions).
        deposits: Deposits plus earnings in the trust (USD millions).

    Returns:
        The unrealised gain (if positive) or loss (if negative), expressed in
        USD millions.
    """

    return calculate_trust_fund_difference(fair_value, deposits)


@_make_tool
def compute_percent_change_tool(previous_value: float, current_value: float) -> float:  # noqa: D401
    """Calculate the percentage change from *previous_value* to *current_value*.

    Formula:
        (previous_value − current_value) / |current_value| × 100

    Args:
        previous_value: Figure from the earlier period (numerator).
        current_value: Figure from the later period (denominator).

    Returns:
        Percentage change expressed as a float (e.g. -12.5 for -12.5%).
    """

    return compute_percent_change(previous_value, current_value)


@_make_tool
def format_as_percent_tool(value: float, rounding: int = 0) -> str:  # noqa: D401
    """Render a numeric *value* as a human-readable percentage string.

    Args:
        value: Numeric value to convert (e.g. 12.34).
        rounding: Decimal places to retain (defaults to 0 for an integer %).

    Returns:
        Formatted percentage such as "12%" or "12.3%".
    """

    return format_as_percent(value, rounding)

###############################################################################
# Supplementary / noise-inducing helpers (not essential for the optimal plan)
###############################################################################


@_make_tool
def list_all_companies_tool() -> List[str]:  # noqa: D401
    """Return the names of all companies present in the synthetic database."""

    return list_all_companies()


@_make_tool
def get_company_segment_tool(company_name: str) -> str:  # noqa: D401
    """Return the business-segment classification for *company_name*.

    Args:
        company_name: Full legal company name (*case-insensitive*).

    Returns:
        A short text label describing the company’s primary segment (e.g.
        "domestic utility", "generation").
    """

    return get_company_segment(company_name)

###############################################################################
# List of all exported tools – this is what *agent_runner.py* imports.
###############################################################################

TOOLS = [
    get_trust_fund_fair_value_tool,
    get_trust_fund_deposits_tool,
    calculate_trust_fund_difference_tool,
    compute_percent_change_tool,
    format_as_percent_tool,
    list_all_companies_tool,
    get_company_segment_tool,
]
