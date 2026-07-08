"""tool_proxy.py

Expose the finance-domain helper functions contained in *tools_augmented.py*
through the `@_make_tool` decorator so they can be consumed by HuggingFace’s
*smolagents* `ToolCallingAgent`.  The list `TOOLS` is what `agent_runner.py`
imports and passes to the agent.
"""
from __future__ import annotations

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level functions implemented in tools_augmented.py ----------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_equity_awards_by_company,
    get_total_fair_value,
    list_allocation_components,
    get_allocation_amount,
    compute_percentage,
    compute_percentage_points,
)

###############################################################################
# Thin wrappers providing rich docstrings & type-hints #########################
###############################################################################

@_make_tool
def list_equity_awards_by_company_tool(company_ticker: str) -> List[str]:
    """Return the names of all equity-award programs for the specified company.

    Args:
        company_ticker: Stock-ticker symbol (e.g. "HFC").

    Returns:
        A list containing the award-name strings that belong to the company.
    """
    return list_equity_awards_by_company(company_ticker)


@_make_tool
def get_total_fair_value_tool(
    company_ticker: str, award_name: str, valuation_date: str
) -> float:
    """Return the *total* fair value (in millions USD) for a specific valuation.

    Args:
        company_ticker: Stock-ticker symbol.
        award_name: Exact equity-award name.
        valuation_date: Valuation date in ISO format (YYYY-MM-DD).

    Returns:
        Total fair value expressed in millions of USD.
    """
    return get_total_fair_value(company_ticker, award_name, valuation_date)


@_make_tool
def list_allocation_components_tool(
    company_ticker: str, award_name: str, valuation_date: str
) -> Dict[str, float]:
    """Return a mapping of allocation component → amount (millions) for a valuation.

    Args:
        company_ticker: Stock-ticker symbol.
        award_name: Exact equity-award name.
        valuation_date: Valuation date (YYYY-MM-DD).

    Returns:
        Dict where keys are component descriptions and values are amounts in
        millions of USD.
    """
    return list_allocation_components(company_ticker, award_name, valuation_date)


@_make_tool
def get_allocation_amount_tool(
    company_ticker: str,
    award_name: str,
    valuation_date: str,
    component_description: str,
) -> float:
    """Return one allocation bucket amount (millions) for the given component.

    Args:
        company_ticker: Stock-ticker symbol.
        award_name: Exact equity-award name.
        valuation_date: Valuation date (YYYY-MM-DD).
        component_description: Component label, e.g. "Post-merger services".

    Returns:
        Allocation amount in millions of USD that matches the component.
    """
    return get_allocation_amount(
        company_ticker, award_name, valuation_date, component_description
    )


@_make_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> str:
    """Convert *part/whole* into a percentage string rounded to *precision* places.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        precision: Decimal places to include (default 1).

    Returns:
        Human-readable percentage string, e.g. "84.9%".
    """
    return compute_percentage(part, whole, precision)


@_make_tool
def compute_percentage_points_tool(part: float, whole: float) -> float:
    """Return *part/whole* × 100 as a raw numeric percentage value.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        Numeric percentage value (e.g. 84.9).  Note: no "%" sign is appended.
    """
    return compute_percentage_points(part, whole)


# ---------------------------------------------------------------------------
# Aggregate list exposed to agent_runner.py ----------------------------------
# ---------------------------------------------------------------------------
TOOLS = [
    list_equity_awards_by_company_tool,
    get_total_fair_value_tool,
    list_allocation_components_tool,
    get_allocation_amount_tool,
    compute_percentage_tool,
    compute_percentage_points_tool,  # kept to mirror full toolset (decoy)
]
