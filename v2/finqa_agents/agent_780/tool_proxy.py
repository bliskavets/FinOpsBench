from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Glue-layer that exposes the helper functions defined in *tools_augmented.py*
so that they can be consumed by HuggingFace’s *smolagents* runtime.

The *smolagents.tools.tool* decorator introspects the wrapped function’s
signature **and** its docstring in order to build an OpenAI-compatible JSON
schema.  Therefore *every* argument must be documented under an ``Args:``
section (and, ideally, a ``Returns:`` section).  Failing to do so raises the
``DocstringParsingException`` seen in the traceback.

Each wrapper below is a wafer-thin pass-through: we immediately forward the
call to the underlying implementation in *tools_augmented.py*.
"""

###############################################################################
# Standard library imports
###############################################################################
from typing import List, Any

###############################################################################
# Third-party imports
###############################################################################
from smolagents.tools import tool as _make_tool  # type: ignore

###############################################################################
# Domain-specific logic (actual work happens here)
###############################################################################
from tools_augmented import (
    list_metric_names,
    get_metric_category,
    list_years_for_metric,
    get_metric_value,
    calculate_difference,
    calculate_percentage_change,
    sum_metric_across_years,
)

###############################################################################
# 1️⃣  Thin wrappers turned into *smolagents* tools
###############################################################################


@_make_tool
def list_metric_names_tool() -> List[str]:
    """Return an alphabetical list of every financial-metric name stored in the database.

    Args:
    Returns:
        A list of metric names (strings) ordered alphabetically.
    """

    return list_metric_names()


@_make_tool
def get_metric_category_tool(metric_name: str) -> str:
    """Return the category (e.g. "expense", "revenue") associated with *metric_name*.

    Args:
        metric_name: The exact (case-insensitive) name of the metric whose
            category you would like to retrieve.
    Returns:
        The category of the supplied metric.
    """

    return get_metric_category(metric_name)


@_make_tool
def list_years_for_metric_tool(metric_name: str) -> List[int]:
    """List all years for which *metric_name* has stored data.

    Args:
        metric_name: The metric of interest (case-insensitive).
    Returns:
        A list of integer years sorted in ascending order.
    """

    return list_years_for_metric(metric_name)


@_make_tool
def get_metric_value_tool(metric_name: str, year: int) -> int:
    """Return the stored value (in *thousands* of USD) for *metric_name* in *year*.

    Args:
        metric_name: Name of the financial metric to look up.
        year: Four-digit calendar year (e.g. ``2016``).
    Returns:
        The value as an integer number of *thousands* of dollars.
    """

    return get_metric_value(metric_name, year)


@_make_tool
def calculate_difference_tool(minuend: float, subtrahend: float) -> float:
    """Compute **minuend − subtrahend**.

    Args:
        minuend: The value from which *subtrahend* will be subtracted.
        subtrahend: The value to subtract.
    Returns:
        The numerical result of the subtraction.
    """

    return calculate_difference(minuend, subtrahend)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    The formula is ``((new_value − old_value) / old_value) * 100`` and the
    function returns the result formatted like ``"13.5%"`` (one decimal place
    plus a percent sign).

    Args:
        old_value: Baseline value (denominator in the calculation).
        new_value: Comparison value (numerator in the calculation).
    Returns:
        A human-readable percentage string with one decimal place.
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def sum_metric_across_years_tool(metric_name: str) -> int:
    """Return the total of *metric_name* across all available years (primarily a distractor).

    Args:
        metric_name: The metric whose values you wish to aggregate.
    Returns:
        Sum of the metric across years, expressed in thousands of USD.
    """

    return sum_metric_across_years(metric_name)


###############################################################################
# 2️⃣  Export list – *agent_runner.py* will import this
###############################################################################
TOOLS: List[Any] = [
    list_metric_names_tool,
    get_metric_category_tool,
    list_years_for_metric_tool,
    get_metric_value_tool,
    calculate_difference_tool,
    calculate_percentage_change_tool,
    sum_metric_across_years_tool,
]

__all__ = ["TOOLS"]