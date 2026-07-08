from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented *domain* helpers to **smolagents** in the form expected
by `agent_runner.py`.

Every function is wrapped with the `@_make_tool` decorator so that the library
can auto-generate the JSON schema that underpins tool calling.

The concrete business logic lives in *tools_augmented.py* – here we simply
forward the calls.
"""

from typing import List, Union

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying implementation functions (imported, *not* re-implemented here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_value,
    list_capex_segments,
    get_capex_for_segment,
    round_to_nearest_million,
    absolute_value,
    add_numbers,
    sum_numbers,
    # Decoy helpers – included for completeness/noise
    get_exchange_rate,
    get_total_loan_commitments,
)

###############################################################################
# Core tools required to solve the question                                   #
###############################################################################


@_make_tool
def get_metric_value_tool(year: int, metric_code: str) -> float:  # noqa: D401
    """Get stored financial metric.

    Args:
        year: Fiscal year of interest (e.g., 2007).
        metric_code: Code such as "free_cash_flow".

    Returns:
        The requested metric value (millions, float).
    """

    return get_metric_value(year, metric_code)


@_make_tool
def list_capex_segments_tool(year: int) -> List[str]:  # noqa: D401
    """List capital-expenditure reporting segments for a year.

    Args:
        year: Fiscal year (e.g., 2007).

    Returns:
        List of segment names (strings).
    """

    return list_capex_segments(year)


@_make_tool
def get_capex_for_segment_tool(year: int, segment: str) -> float:  # noqa: D401
    """Retrieve cap-ex spending for one segment.

    Args:
        year: Fiscal year.
        segment: Segment name returned by `list_capex_segments_tool`.

    Returns:
        Capital-spending cash outflow as *negative* float (millions).
    """

    return get_capex_for_segment(year, segment)


@_make_tool
def round_to_nearest_million_tool(value: Union[int, float]) -> int:  # noqa: D401
    """Round a value to the nearest whole million.

    Args:
        value: Numeric amount to round.

    Returns:
        Rounded integer (millions).
    """

    return round_to_nearest_million(value)


@_make_tool
def absolute_value_tool(value: Union[int, float]) -> float:  # noqa: D401
    """Absolute (non-negative) value.

    Args:
        value: Number that may be positive or negative.

    Returns:
        Absolute value as float.
    """

    return absolute_value(value)


@_make_tool
def add_numbers_tool(a: Union[int, float], b: Union[int, float]) -> float:  # noqa: D401
    """Add two numbers.

    Args:
        a: First addend.
        b: Second addend.

    Returns:
        Sum of *a* and *b* as float.
    """

    return add_numbers(a, b)


@_make_tool
def sum_numbers_tool(numbers: List[Union[int, float]]) -> float:  # noqa: D401
    """Sum a list of numbers.

    Args:
        numbers: List of numeric values.

    Returns:
        Arithmetic sum as float.
    """

    return sum_numbers(numbers)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution     #
###############################################################################


@_make_tool
def get_exchange_rate_tool(year: int, pair: str) -> float:  # noqa: D401
    """Historical FX rate (decoy).

    Args:
        year: Fiscal year (e.g., 2007).
        pair: Currency pair string such as "EUR/USD".

    Returns:
        Mid-market exchange rate as float.
    """

    return get_exchange_rate(year, pair)


@_make_tool
def get_total_loan_commitments_tool(year: int) -> float:  # noqa: D401
    """Total committed loan facilities (decoy).

    Args:
        year: Fiscal year.

    Returns:
        Total committed amount (millions, float).
    """

    return get_total_loan_commitments(year)


###############################################################################
# Public list consumed by *agent_runner.py*                                   #
###############################################################################

TOOLS = [
    # Essential tools for the task
    get_metric_value_tool,
    list_capex_segments_tool,
    get_capex_for_segment_tool,
    round_to_nearest_million_tool,
    absolute_value_tool,
    add_numbers_tool,
    sum_numbers_tool,
    # Optional/decoy tools
    get_exchange_rate_tool,
    get_total_loan_commitments_tool,
]
