from __future__ import annotations

"""tool_proxy.py
=================
Expose the callable *smolagents* tools that wrap the low-level helper
functions implemented in ``tools_augmented.py``.

The *smolagents* JSON-schema generator is **strict**: every argument MUST be
listed – with a short textual description – inside an ``Args:`` section that
uses the Google-style docstring format.  Failing to do so raises a
``DocstringParsingException`` such as the one shown in the traceback.

Therefore all wrappers below follow this exact convention so that
``smolagents.tools.tool`` can successfully derive the parameter schema.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-logic functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    compute_absolute_difference,
    compute_percentage_increase,
    format_percentage,
    get_quarterly_obligation,
    get_total_annual_revenue,
    list_available_quarters,
    sum_obligation_adjustments,
)

# ---------------------------------------------------------------------------
# Tool wrappers with *Google-style* docstrings required by *smolagents*
# ---------------------------------------------------------------------------


@_make_tool
def get_quarterly_obligation_tool(year: int, quarter: str) -> float:  # noqa: D401
    """Return the asset-retirement obligation for a specific quarter.

    Args:
        year (int): Calendar year (for example ``2009``).
        quarter (str): Fiscal quarter – one of ``"Q1"``, ``"Q2"``, ``"Q3"`` or
            ``"Q4"`` (case-sensitive).

    Returns:
        float: The obligation balance **in millions of USD** recorded at the
        *end* of the specified quarter.
    """

    return get_quarterly_obligation(year, quarter)


@_make_tool
def compute_percentage_increase_tool(new_value: float, old_value: float) -> float:  # noqa: D401
    """Compute the percentage growth from *old_value* to *new_value*.

    Args:
        new_value (float): The more recent (or *after*) numeric value.
        old_value (float): The earlier (or *before*) numeric value serving as
            the baseline.

    Returns:
        float: Percentage change (e.g. ``10.0`` for a 10 % increase).
    """

    return compute_percentage_increase(new_value, old_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format a numeric percentage with a given precision.

    Args:
        value (float): Raw percentage value – for instance ``14.2857``.
        decimals (int, optional): Number of digits after the decimal point.
            Defaults to ``1``.

    Returns:
        str: Formatted percentage, e.g. ``"14.3%"``.
    """

    return format_percentage(value, decimals)


# ----------------------------- Distraction tools ----------------------------


@_make_tool
def sum_obligation_adjustments_tool(year: int) -> float:  # noqa: D401
    """Return the *net* obligation adjustments booked in a year.

    Args:
        year (int): Fiscal year of interest (e.g. ``2008``).

    Returns:
        float: Net adjustment amount in millions of USD.
    """

    return sum_obligation_adjustments(year)


@_make_tool
def get_total_annual_revenue_tool(year: int) -> float:  # noqa: D401
    """Fetch the company’s total revenue for a given year (noise helper).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Revenue (in millions of USD).
    """

    return get_total_annual_revenue(year)


@_make_tool
def compute_absolute_difference_tool(a: float, b: float) -> float:  # noqa: D401
    """Return the absolute numerical gap ``|a − b|``.

    Args:
        a (float): First numeric value.
        b (float): Second numeric value.

    Returns:
        float: The absolute difference between *a* and *b*.
    """

    return compute_absolute_difference(a, b)


@_make_tool
def list_available_quarters_tool(year: int) -> List[str]:  # noqa: D401
    """List the quarters that have obligation data for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        List[str]: Quarters present in the DB, e.g. ``["Q1", "Q2", "Q3", "Q4"]``.
    """

    return list_available_quarters(year)


# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_quarterly_obligation_tool,
    compute_percentage_increase_tool,
    format_percentage_tool,
    # – distractions –
    sum_obligation_adjustments_tool,
    get_total_annual_revenue_tool,
    compute_absolute_difference_tool,
    list_available_quarters_tool,
]
