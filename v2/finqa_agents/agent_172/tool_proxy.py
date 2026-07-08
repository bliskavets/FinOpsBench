from __future__ import annotations

"""tool_proxy.py – exposes the helper functions contained in
``tools_augmented.py`` as *smolagents* Tool objects.

The `smolagents.tools.tool` decorator introspects a function’s **type hints**
*and* its **docstring** in order to build an OpenAI-compatible JSON schema.  
Every argument appearing in the function signature *must* be documented inside
an ``Args:`` section of the docstring; otherwise the decorator raises a
``DocstringParsingException``.  The previous version of this file was missing
those per-argument descriptions, which is why agent_runner.py crashed on
import.  This revision adds fully-fledged Google-style docstrings for every
wrapper function so that schema generation succeeds.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_segment_quarterly_operating_income,
    get_consolidated_quarterly_operating_income,
    sum_numbers,
    calculate_percentage,
    # Distraction helpers (not needed for the optimal path, but we expose them
    # so that the public API exactly mirrors the original environment)
    get_segment_quarterly_revenue,
    get_segment_quarterly_marketing_expense,
)

###############################################################################
# Primary tools – required for solving the user’s question
###############################################################################


@_make_tool
def get_segment_quarterly_operating_income_tool(segment_name: str, year: int) -> List[float]:
    """Return the quarterly operating-income figures for a business segment.

    Args:
        segment_name: Human-readable segment name (e.g. ``"north america"``).
        year: Fiscal year for which the data are requested (e.g. ``2016``).

    Returns:
        A list with **four** floats representing Q1 → Q4 operating income,
        each expressed in *thousands of USD*.
    """

    return get_segment_quarterly_operating_income(segment_name, year)


@_make_tool
def get_consolidated_quarterly_operating_income_tool(year: int) -> List[float]:
    """Return company-wide consolidated quarterly operating-income figures.

    Args:
        year: Fiscal year for which the consolidated data are requested.

    Returns:
        A list with four floats – Q1 through Q4 operating income (thousands of
        USD) at the consolidated level.
    """

    return get_consolidated_quarterly_operating_income(year)


@_make_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values to be added together.

    Returns:
        The sum of *values* as a float.
    """

    return sum_numbers(values)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Compute ``part / whole`` as a formatted percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        decimals: Number of decimal places to include in the formatted output.

    Returns:
        Percentage formatted as a string, suffixed with the percent sign
        (e.g. ``"97.8%"``).
    """

    return calculate_percentage(part, whole, decimals)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def get_segment_quarterly_revenue_tool(segment_name: str, year: int) -> List[float]:
    """Return quarterly *revenue* figures for a business segment (distractor).

    Args:
        segment_name: Segment name (case-insensitive).
        year: Fiscal year for which the data are requested.

    Returns:
        List with four floats – Q1 through Q4 revenue (thousands of USD).
    """

    return get_segment_quarterly_revenue(segment_name, year)


@_make_tool
def get_segment_quarterly_marketing_expense_tool(segment_name: str, year: int) -> List[float]:
    """Return quarterly marketing-expense figures for a segment (distractor).

    Args:
        segment_name: Segment name (case-insensitive).
        year: Fiscal year for which the data are requested.

    Returns:
        List with four floats – Q1 through Q4 marketing expenses (thousands of
        USD).
    """

    return get_segment_quarterly_marketing_expense(segment_name, year)

###############################################################################
# Public export – agent_runner.py imports this list directly
###############################################################################

TOOLS = [
    get_segment_quarterly_operating_income_tool,
    get_consolidated_quarterly_operating_income_tool,
    sum_numbers_tool,
    calculate_percentage_tool,
    # Low-priority helpers added at the end
    get_segment_quarterly_revenue_tool,
    get_segment_quarterly_marketing_expense_tool,
]
