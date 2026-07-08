from __future__ import annotations

"""tool_proxy.py

This file exposes the exact same toolset defined in *tools_augmented.py* but
wraps each callable with the ``@tool`` decorator from *smolagents* so that they
can be consumed by the generic runner (agent_runner.py).
"""

from typing import List, Tuple

from tools_augmented import (
    get_available_years,
    get_metric_names_for_year,
    get_metric_amount,
    compute_difference,
    add_values,
    format_one_decimal,
    list_revenue_components,
    list_business_segments,
    get_segment_revenue,
)

# ---------------------------------------------------------------------------
# Import the decorator – fall back to a no-op if *smolagents* is absent
# (makes the file importable in offline / unit-test contexts).
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – the real eval env provides smolagents

    def _make_tool(fn):  # type: ignore
        """Dummy passthrough decorator used when *smolagents* is unavailable."""

        return fn

# ---------------------------------------------------------------------------
# 🛠️  Wrap each underlying function so the agent can call it.
# ---------------------------------------------------------------------------


@_make_tool
def get_available_years_tool() -> List[int]:
    """Return each fiscal year present in the finance database.

    Returns:
        Sorted list of available fiscal years.
    """

    return get_available_years()


@_make_tool
def get_metric_names_for_year_tool(year: int) -> List[str]:
    """List the financial-metric names recorded for *year*.

    Args:
        year: Fiscal year (e.g., 2007).

    Returns:
        Alphabetically-sorted list of metric names.
    """

    return get_metric_names_for_year(year)


@_make_tool
def get_metric_amount_tool(year: int, metric_name: str) -> float:
    """Fetch the amount for *metric_name* in *year*.

    Args:
        year: Fiscal year (e.g., 2007).
        metric_name: Metric name (e.g., "net_revenue").

    Returns:
        Amount stored in the database.
    """

    return get_metric_amount(year, metric_name)


@_make_tool
def compute_difference_tool(later_value: float, earlier_value: float) -> float:
    """Return *later_value − earlier_value*.

    Args:
        later_value: Minuend.
        earlier_value: Subtrahend.

    Returns:
        Arithmetic difference.
    """

    return compute_difference(later_value, earlier_value)


@_make_tool
def add_values_tool(values: List[float]) -> float:
    """Return the sum of the numbers in *values*.

    Args:
        values: List of numbers.

    Returns:
        Sum of the list.
    """

    return add_values(values)


@_make_tool
def format_one_decimal_tool(value: float) -> str:
    """Format *value* rounded to one decimal place.

    Args:
        value: Number to format.

    Returns:
        String with one decimal place.
    """

    return format_one_decimal(value)


@_make_tool
def list_revenue_components_tool(year: int) -> List[Tuple[str, float]]:
    """Return revenue-variance components for *year* (decoy helper).

    Args:
        year: Fiscal year.

    Returns:
        List of (component, amount) pairs.
    """

    return list_revenue_components(year)


@_make_tool
def list_business_segments_tool() -> List[str]:
    """List distinct business-segment names in the database.

    Returns:
        Segment names.
    """

    return list_business_segments()


@_make_tool
def get_segment_revenue_tool(year: int, segment: str) -> float:
    """Return the revenue for *segment* in *year* (noise tool).

    Args:
        year: Fiscal year.
        segment: Business segment name.

    Returns:
        Revenue amount.
    """

    return get_segment_revenue(year, segment)


# ---------------------------------------------------------------------------
# List of tool callables exposed to *smolagents* – imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_available_years_tool,
    get_metric_names_for_year_tool,
    get_metric_amount_tool,
    compute_difference_tool,
    add_values_tool,
    format_one_decimal_tool,
    list_revenue_components_tool,
    list_business_segments_tool,
    get_segment_revenue_tool,
]