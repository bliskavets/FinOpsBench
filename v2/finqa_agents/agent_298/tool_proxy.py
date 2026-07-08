from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list of *smolagents* tool wrappers (TOOLS) that mirror the callable
functions defined in ``tools_augmented.py``.  The agent_runner script imports
this module and passes the resulting ``TOOLS`` list to *smolagents* so the LLM
can invoke them during reasoning.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_compensation_components,
    get_component_amount,
    compute_sum,
    get_stock_comp_total_via_view,
    list_tax_benefits,
    get_tax_benefit_amount,
    absolute_value,
    compute_rate,
    # Distractors
    get_department_salary_total,
    get_other_expenses,
)

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_compensation_components_tool(year: int) -> List[Tuple[str, float]]:
    """Return individual stock-compensation components for *year*.

    Args:
        year: Fiscal year (e.g., 2015).

    Returns:
        A list of ``(component, amount)`` tuples, for example::
            [("options", 2.0), ("rsus", 8.0), ("espp", 1.0)]
    """
    return list_compensation_components(year)


@_make_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Fetch the monetary amount for a single compensation *component*.

    Args:
        year: Fiscal year (e.g., 2015).
        component: Component name ("options", "rsus", or "espp").

    Returns:
        Amount in USD *millions*.
    """
    return get_component_amount(year, component)


@_make_tool
def compute_sum_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: List of numeric values.

    Returns:
        Sum of the supplied numbers.
    """
    return compute_sum(numbers)


@_make_tool
def get_stock_comp_total_via_view_tool(year: int) -> float:
    """Return total stock-based compensation for *year* using the SQL view.

    Args:
        year: Fiscal year (e.g., 2015).

    Returns:
        Total stock-based compensation (USD millions).
    """
    return get_stock_comp_total_via_view(year)


@_make_tool
def list_tax_benefits_tool(year: int) -> List[Tuple[str, float]]:
    """List all tax-benefit entries for *year*.

    Args:
        year: Fiscal year (e.g., 2015).

    Returns:
        List of ``(benefit_type, amount)`` tuples where *amount* is typically
        negative for benefits.
    """
    return list_tax_benefits(year)


@_make_tool
def get_tax_benefit_amount_tool(year: int, benefit_type: str = "stock_comp") -> float:
    """Return the monetary amount for a specified *benefit_type* in *year*.

    Args:
        year: Fiscal year (e.g., 2015).
        benefit_type: Benefit type identifier (default ``"stock_comp"``).

    Returns:
        Monetary amount (usually negative) in USD millions.
    """
    return get_tax_benefit_amount(year, benefit_type)


@_make_tool
def absolute_value_tool(value: float) -> float:
    """Return the absolute value of *value*.

    Args:
        value: Numeric value (positive or negative).

    Returns:
        Absolute value of *value*.
    """
    return absolute_value(value)


@_make_tool
def compute_rate_tool(numerator: float, denominator: float, as_percentage: bool = True) -> float:
    """Compute ``numerator ÷ denominator`` (optionally expressed as a percent).

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio.
        as_percentage: When True (default), multiply result by 100.

    Returns:
        The resulting ratio; if *as_percentage* is True, the value is a %.
    """
    return compute_rate(numerator, denominator, as_percentage)


# ------------------------------- Distractors --------------------------------


@_make_tool
def get_department_salary_total_tool(department_name: str) -> float:
    """Return total salary expense for a department (distractor).

    Args:
        department_name: Department name (e.g., "Finance").

    Returns:
        Total salary expense (USD millions).  Not required to answer the main
        tax-benefit question but provided to increase search space complexity.
    """
    return get_department_salary_total(department_name)


@_make_tool
def get_other_expenses_tool(year: int, category: str) -> float:
    """Return other operating expenses for *year* and *category* (distractor).

    Args:
        year: Fiscal year (e.g., 2015).
        category: Expense category (e.g., "marketing").

    Returns:
        Amount in USD millions.
    """
    return get_other_expenses(year, category)


# ---------------------------------------------------------------------------
# Public list of tool objects expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_compensation_components_tool,
    get_component_amount_tool,
    compute_sum_tool,
    get_stock_comp_total_via_view_tool,
    list_tax_benefits_tool,
    get_tax_benefit_amount_tool,
    absolute_value_tool,
    compute_rate_tool,
    # Distractors
    get_department_salary_total_tool,
    get_other_expenses_tool,
]
