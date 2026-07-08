from __future__ import annotations

"""tool_proxy.py

Expose every helper in *tools_augmented.py* as an *smolagents* tool so that
agent_runner.py can wire them into a ToolCallingAgent.

Each wrapper function MUST have a Google-style docstring with an "Args" and
"Returns" section because *smolagents* parses those docstrings to build the JSON
schema that is sent to the LLM.  Omitting the per-argument descriptions causes
`DocstringParsingException`, which is what the traceback in the prompt shows.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_stock_option_grants,
    get_rsu_grants,
    get_annual_fair_value_summary,
    get_annual_metric,
    compute_weighted_average,
    compute_simple_average,
    compute_difference,
    compute_percentage_change,
)

###############################################################################
#                           DATABASE RETRIEVAL TOOLS                          #
###############################################################################


@_make_tool
def get_stock_option_grants_tool(year: int) -> List[Tuple[float, int]]:
    """Fetch all *STOCK_OPTION* grants for the specified fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. ``2016``).

    Returns:
        A list of tuples ``(fair_value, quantity)`` for every *STOCK_OPTION*
        grant made in *year*.
    """

    return get_stock_option_grants(year)


@_make_tool
def get_rsu_grants_tool(year: int) -> List[Tuple[float, int]]:
    """Fetch all RSU grants for the specified fiscal year (distractor tool).

    Args:
        year: Four-digit fiscal year.

    Returns:
        A list of tuples ``(fair_value, quantity)`` for every RSU grant made in
        *year*.
    """

    return get_rsu_grants(year)


@_make_tool
def get_annual_fair_value_summary_tool(year: int) -> float:
    """Return the company-reported weighted-average fair value for *year*.

    Args:
        year: Four-digit fiscal year.

    Returns:
        Weighted-average fair value per stock option (USD) as disclosed by the
        company for the requested year.
    """

    return get_annual_fair_value_summary(year)


@_make_tool
def get_annual_metric_tool(year: int, metric_name: str) -> float:
    """Return the value of an auxiliary annual metric (e.g. ``"volatility"``).

    Args:
        year: Four-digit fiscal year.
        metric_name: Name of the metric to fetch (case-sensitive).

    Returns:
        Numeric value of the requested metric for *year*.
    """

    return get_annual_metric(year, metric_name)


###############################################################################
#                            NUMERIC / MATH TOOLS                             #
###############################################################################


@_make_tool
def compute_weighted_average_tool(values: List[float], weights: List[int]) -> float:
    """Compute a weighted average of ``values`` using ``weights``.

    Args:
        values: List of numeric values.
        weights: List of integer weights *parallel* to ``values``.

    Returns:
        Weighted average calculated as ``sum(v * w) / sum(weights)``.
    """

    return compute_weighted_average(values, weights)


@_make_tool
def compute_simple_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of the supplied numbers.

    Args:
        numbers: Non-empty list of numeric values.

    Returns:
        The arithmetic mean of ``numbers``.
    """

    return compute_simple_average(numbers)


@_make_tool
def compute_difference_tool(new_value: float, old_value: float) -> float:
    """Compute a simple difference (``new_value − old_value``).

    Args:
        new_value: The later / updated value.
        old_value: The baseline / earlier value.

    Returns:
        The raw difference ``new_value − old_value``.
    """

    return compute_difference(new_value, old_value)


@_make_tool
def compute_percentage_change_tool(delta: float, baseline: float) -> float:
    """Convert an absolute change into a percentage change.

    Args:
        delta: Absolute change (e.g. ``new_value − old_value``).
        baseline: The baseline value against which the change is measured
            (*old_value*).

    Returns:
        Percentage change expressed as ``(delta / baseline) * 100``.  Positive
        for an increase, negative for a decrease.
    """

    return compute_percentage_change(delta, baseline)


###############################################################################
#                               PUBLIC EXPORT                                 #
###############################################################################

TOOLS = [
    get_stock_option_grants_tool,
    get_rsu_grants_tool,
    get_annual_fair_value_summary_tool,
    get_annual_metric_tool,
    compute_weighted_average_tool,
    compute_simple_average_tool,
    compute_difference_tool,
    compute_percentage_change_tool,
]
