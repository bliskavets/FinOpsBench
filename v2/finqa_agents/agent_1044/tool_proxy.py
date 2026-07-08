from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions found in *tools_augmented.py*
through the *@smolagents.tools.tool* decorator so that *agent_runner.py*
can import a single variable – ``TOOLS`` – containing all wrapped Tool
objects.

Only thin wrappers are added; all business logic lives in
*tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore

from tools_augmented import (
    list_years_with_financial_data,
    list_components_for_year,
    get_component_amount,
    compute_percent_change,
    get_random_component_amount,
)

# ---------------------------------------------------------------------------
# Wrapped tool functions
# ---------------------------------------------------------------------------


@_make_tool
def list_years_with_financial_data_tool() -> List[int]:
    """Return every fiscal year that has **any** financial data stored.

    Returns:
        A list of fiscal years sorted in ascending order.
    """

    return list_years_with_financial_data()


@_make_tool
def list_components_for_year_tool(year: int) -> List[str]:
    """List all component names recorded for a given fiscal year.

    Args:
        year: Fiscal year (e.g., ``2015``).
    Returns:
        A list of component identifiers such as ``["net_revenue", "tax_expense", …]``.
    """

    return list_components_for_year(year)


@_make_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Return the monetary amount (in millions of USD) for *component* in *year*.

    Args:
        year: Fiscal year (e.g., ``2016``).
        component: Component identifier (e.g., ``"net_revenue"``).
    Returns:
        The amount expressed in *millions of dollars*.
    """

    return get_component_amount(year, component)


@_make_tool
def compute_percent_change_tool(old_value: float, new_value: float, rounding: int | None = 2) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Formula: 100 × (new − old) / old.

    Args:
        old_value: Baseline value.
        new_value: New or current value.
        rounding: Number of decimal places to round to (default **2**).
    Returns:
        The percent change rounded to the requested precision.
    """

    rounding = 2 if rounding is None else int(rounding)
    return compute_percent_change(old_value, new_value, rounding)


@_make_tool
def get_random_component_amount_tool(year: int) -> float:
    """Return the amount of an arbitrary component for *year* (diagnostic / distractor).

    Args:
        year: Fiscal year from which to fetch a random component amount.
    Returns:
        Monetary amount (millions) of a randomly chosen component.
    """

    return get_random_component_amount(year)


# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_years_with_financial_data_tool,
    list_components_for_year_tool,
    get_component_amount_tool,
    compute_percent_change_tool,
    get_random_component_amount_tool,
]
